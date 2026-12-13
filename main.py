"""
=========================================================
IBSMTS - Institutional Bitcoin Smart Money Trading System
Main Application
Version: 5.0

Run Modes:
  python main.py              -> Analysis only (no trading)
  python main.py --mode paper -> Full paper trading loop
=========================================================
"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, timezone
from typing import Any

import pandas as pd

from config import (
    PROJECT_NAME,
    VERSION,
    SYMBOL,
    TIMEFRAME,
    LEVERAGE,
    USE_TESTNET,
    ACCOUNT_RISK_PERCENT,
    BINANCE_API_KEY,
    BINANCE_API_SECRET,
    DEMO_TEST_VERIFIED,
    DEMO_TRADING_ENABLED,
    LIVE_TRADING_ENABLED,
)
from utils.logger import get_logger

# --- Data Layer ---
from data.binance_client import BinanceClient
from data.market_data import MarketData
from data.exchange_limits import get_futures_symbol_limits

# --- SMC Layer ---
from smc import (
    SwingDetector,
    MarketStructure,
    BreakOfStructure,
    ChangeOfCharacter,
    OrderBlockDetector,
    BreakerBlockDetector,
    FairValueGapDetector,
    ImbalanceDetector,
    LiquidityDetector,
    LiquiditySweepDetector,
    EqualLevelsDetector,
    PremiumDiscountDetector,
)

# --- Price Action Layer ---
from price_action.candlestick import (
    PinBarDetector,
    DojiDetector,
    HammerDetector,
    HangingManDetector,
    MarubozuDetector,
    ShootingStarDetector,
    SpinningTopDetector,
)
from price_action.chart_patterns import (
    DoubleTopDetector,
    DoubleBottomDetector,
    HeadShouldersDetector,
    InverseHeadShouldersDetector,
    TriangleDetector,
    WedgeDetector,
    FlagDetector,
    PennantDetector,
)

# --- Engine Layer ---
from engine.confluence import ConfluenceEngine
from engine.signal_generator import SignalGenerator
from engine.confirmation_engine import ConfirmationEngine
from engine.risk_manager import RiskManager

# --- Paper Trading Layer ---
from trading.paper_trading import PaperTradingEngine
from trading.live_futures_executor import LiveFuturesExecutor
from trading.live_state import mark_processed, was_processed

# --- Reports Layer ---
from reports.trade_report import TradeReport
from reports.performance_report import PerformanceReport

logger = get_logger("MAIN")


def print_banner(mode: str = "ANALYSIS") -> None:
    """Display system banner."""
    print()
    print("=" * 65)
    print(f"  {PROJECT_NAME} v{VERSION}")
    print("=" * 65)
    print(f"  Mode        : {mode.upper()}")
    print(f"  Datetime    : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Symbol      : {SYMBOL}")
    print(f"  Timeframe   : {TIMEFRAME}")
    print(f"  Leverage    : {LEVERAGE}x")
    print(f"  Risk/Trade  : {ACCOUNT_RISK_PERCENT}%")
    print(f"  Testnet     : {USE_TESTNET}")
    print("=" * 65)
    print()


# =============================================================
# STEP 1: SMC Analysis Pipeline
# =============================================================

def run_smc_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Run the 12-detector causal SMC pipeline."""
    logger.info("--- Running SMC Analysis Pipeline ---")
    df = SwingDetector().detect(df)
    df = MarketStructure().detect(df)
    df = BreakOfStructure().detect(df)
    df = ChangeOfCharacter().detect(df)
    df = OrderBlockDetector().detect(df)
    df = BreakerBlockDetector().detect(df)
    df = FairValueGapDetector().detect(df)
    df = ImbalanceDetector().detect(df)
    df = LiquidityDetector().detect(df)
    df = LiquiditySweepDetector().detect(df)
    df = EqualLevelsDetector().detect(df)
    df = PremiumDiscountDetector().detect(df)
    logger.info("SMC Analysis Pipeline complete.")
    return df


# =============================================================
# STEP 2: Price Action Pipeline
# =============================================================

def run_price_action_analysis(df: pd.DataFrame) -> dict[str, Any]:
    """Run the 15-detector Price Action pipeline on the last candle."""
    logger.info("--- Running Price Action Pipeline ---")
    candles = df.to_dict(orient="records")

    results: dict[str, Any] = {}
    candlestick_detectors = [
        PinBarDetector(), DojiDetector(), HammerDetector(),
        HangingManDetector(), MarubozuDetector(),
        ShootingStarDetector(), SpinningTopDetector(),
    ]
    chart_pattern_detectors = [
        DoubleTopDetector(), DoubleBottomDetector(),
        HeadShouldersDetector(), InverseHeadShouldersDetector(),
        TriangleDetector(), WedgeDetector(),
        FlagDetector(), PennantDetector(),
    ]

    for det in candlestick_detectors + chart_pattern_detectors:
        try:
            result = det.detect(candles)
            name = type(det).__name__.replace("Detector", "")
            if result.get("detected"):
                results[name] = result
        except Exception as e:
            logger.warning(f"{type(det).__name__} error: {e}")

    detected = list(results.keys())
    logger.info(f"Price Action: {len(detected)} patterns detected ? {detected}")
    return results


# =============================================================
# STEP 3: Engine Pipeline
# =============================================================

def filter_closed_candles(df: pd.DataFrame, now_ms: int | None = None) -> pd.DataFrame:
    """Return only rows whose exchange close timestamp has passed."""
    if "close_time" not in df.columns:
        raise ValueError("Kline data must include close_time")
    if now_ms is None:
        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    close_times = pd.to_numeric(df["close_time"], errors="coerce")
    return df.loc[close_times.notna() & (close_times <= now_ms)].copy()


def run_engine_pipeline(
    df: pd.DataFrame,
    account_balance: float,
    current_exposure: float = 0.0,
    exchange_limits: dict | None = None,
) -> pd.DataFrame:
    """Run Confluence ? Signal ? Confirmation ? Risk Manager."""
    logger.info("--- Running Engine Pipeline ---")

    df = ConfluenceEngine().detect(df)
    df = SignalGenerator().generate(df)
    df = ConfirmationEngine().confirm(df)
    df = RiskManager(
        account_balance=account_balance,
        risk_percent=ACCOUNT_RISK_PERCENT,
        leverage=LEVERAGE,
        current_exposure=current_exposure,
        exchange_limits=exchange_limits,
    ).calculate(df)

    buy_signals = int(df["signal"].eq("BUY").sum())
    sell_signals = int(df["signal"].eq("SELL").sum())
    confirmed = int(df.get("trade_allowed", pd.Series(False)).sum())
    logger.info(
        f"Engine Pipeline complete | BUY={buy_signals} | SELL={sell_signals} | Confirmed={confirmed}"
    )
    return df


# =============================================================
# STEP 4: Paper Trading Loop
# =============================================================

def run_paper_trading_cycle(
    df: pd.DataFrame,
    paper_engine: PaperTradingEngine,
    pa_results: dict[str, Any],
) -> None:
    """Process the last candle through the paper trading engine."""
    last = df.iloc[-1]
    signal = str(last.get("signal", "WAIT"))
    trade_allowed = bool(last.get("trade_allowed", False))
    if paper_engine.account.last_processed_candle_id == str(last.get("open_time", df.index[-1])):
        logger.info("Last candle %s was already processed; skipping duplicate cycle.", paper_engine.account.last_processed_candle_id)
        return

    current_price = float(last["close"])
    candle_high = float(last["high"])
    candle_low = float(last["low"])
    stop_loss = float(last.get("stop_loss", current_price * 0.995))
    take_profit = float(last.get("take_profit", current_price * 1.01))
    position_size = float(last.get("position_size", 0.0))
    confluence_score = float(last.get("confluence_score", 0))

    # Build setup type label from detected PA patterns
    pa_patterns = ", ".join(pa_results.keys()) if pa_results else "SMC"
    setup_type = f"SMC+PA: {pa_patterns}" if pa_results else "SMC"

    events = paper_engine.process_candle(
        signal=signal,
        current_price=current_price,
        candle_high=candle_high,
        candle_low=candle_low,
        stop_loss=stop_loss,
        take_profit=take_profit,
        position_size=position_size,
        symbol=SYMBOL,
        confluence_score=confluence_score,
        trade_allowed=trade_allowed,
        setup_type=setup_type,
        candle_id=str(last.get("open_time", df.index[-1])),
    )

    print(f"\n  {'-'*55}")
    print(f"  {'Candle Analysis':}")
    print(f"  Price       : ${current_price:,.2f}")
    print(f"  Signal      : {signal} | Allowed: {trade_allowed}")
    print(f"  Bias        : {last.get('market_bias', 'N/A')} | Score: {confluence_score:.0f}")
    print(f"  Strength    : {last.get('signal_strength', 'N/A')}")
    if signal in ("BUY", "SELL") and trade_allowed:
        print(f"  SL          : ${stop_loss:,.2f}")
        print(f"  TP          : ${take_profit:,.2f}")
        print(f"  Size        : {position_size:.6f} BTC")
    if events:
        for ev in events:
            pnl_str = f"${ev['pnl']:+.2f}"
            print(f"  CLOSED      : #{ev['trade_id']} {ev['exit_reason']} PnL={pnl_str}")
    print(f"  {'-'*55}")


# =============================================================
# STEP 5: Generate Final Report
# =============================================================

def print_performance_report(paper_engine: PaperTradingEngine) -> None:
    """Print and save performance report to reports/output/."""
    trades = paper_engine.closed_trades
    if not trades:
        print("\n  No closed trades yet — keep running to accumulate data!\n")
        return

    reporter = PerformanceReport(
        trades=trades,
        initial_capital=paper_engine.account.initial_balance,
    )
    saved = reporter.save_all(
        output_dir="reports/output",
        base_name=f"paper_trading_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
    )
    print(reporter.generate_markdown())
    print(f"\n  Reports saved to:")
    for fmt, path in saved.items():
        print(f"    [{fmt.upper()}] {path}")


# =============================================================
# MAIN ENTRY POINT
# =============================================================

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="IBSMTS Trading System")
    parser.add_argument(
        "--mode",
        choices=["analysis", "paper", "demo", "live"],
        default="analysis",
        help="Run mode: analysis, paper (local simulation), demo (Binance testnet), or live (production)",
    )
    parser.add_argument(
        "--balance",
        type=float,
        default=10000.0,
        help="Paper trading virtual starting balance (default: 10000.0)",
    )
    parser.add_argument(
        "--candles",
        type=int,
        default=200,
        help="Number of candles to fetch per cycle (default: 200)",
    )
    parser.add_argument(
        "--loop",
        action="store_true",
        help="Run continuously every candle close (15 min for 15m TF)",
    )
    parser.add_argument(
        "--confirm-live",
        action="store_true",
        help="Required acknowledgement before production Binance orders are enabled",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset paper trading session and start fresh",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    mode = args.mode.upper()
    print_banner(mode)

    if mode == "DEMO":
        if not USE_TESTNET:
            raise SystemExit("Demo mode requires BINANCE_USE_TESTNET=true; no order sent.")
        if not DEMO_TRADING_ENABLED:
            raise SystemExit("Demo orders blocked: enable BINANCE_DEMO_TRADING_ENABLED=true.")
    if mode == "LIVE":
        if USE_TESTNET:
            raise SystemExit("Live mode requires BINANCE_USE_TESTNET=false; no order sent.")
        if not DEMO_TEST_VERIFIED:
            raise SystemExit("Live mode blocked: run demo mode and set BINANCE_DEMO_VERIFIED=true after verifying it.")
        if not LIVE_TRADING_ENABLED:
            raise SystemExit("Live orders blocked: enable BINANCE_LIVE_TRADING_ENABLED=true.")
        if not args.confirm_live:
            raise SystemExit("Production orders blocked: pass --confirm-live after demo verification.")

    # --- Data Layer ---
    market_data = MarketData()

    # --- Optional trading engines ---
    paper_engine: PaperTradingEngine | None = None
    live_executor: LiveFuturesExecutor | None = None
    if mode in {"DEMO", "LIVE"}:
        if not BINANCE_API_KEY or not BINANCE_API_SECRET:
            raise SystemExit("Trading blocked: configure the Binance API key and secret.")
        live_executor = LiveFuturesExecutor(market_data.client.client, mode=mode.lower())
        live_executor.configure(SYMBOL, LEVERAGE)

    if mode == "PAPER":
        paper_engine = PaperTradingEngine(
            initial_balance=args.balance,
            max_open_positions=3,
            load_session=not args.reset,
        )
        if args.reset:
            paper_engine.reset_session()
        paper_engine.print_summary()

    exchange_limits = None
    if mode in {"PAPER", "DEMO", "LIVE"}:
        exchange_limits = get_futures_symbol_limits(market_data.client.client, SYMBOL) or {}
        if not exchange_limits:
            if mode in {"DEMO", "LIVE"}:
                raise SystemExit("Trading blocked: could not load Binance symbol filters and leverage brackets.")
            logger.error("Cannot retrieve Binance symbol limits; paper-trading entries are disabled.")

    cycle = 0
    try:
        while True:
            cycle += 1
            print(f"\n{'='*65}")
            print(f"  CYCLE #{cycle} — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"{'='*65}")

            # --- Fetch Data ---
            df = market_data.get_klines(symbol=SYMBOL, interval=TIMEFRAME, limit=args.candles)
            if df.empty:
                logger.error("No data received from Binance. Skipping cycle.")
                if not args.loop:
                    break
                time.sleep(60)
                continue

            try:
                df = filter_closed_candles(df)
            except ValueError as error:
                logger.error("%s; refusing to process unverified candles.", error)
                if not args.loop:
                    break
                time.sleep(60)
                continue
            if df.empty:
                logger.info("No closed candles available yet; skipping cycle.")
                if not args.loop:
                    break
                time.sleep(60)
                continue

            logger.info(f"Fetched {len(df)} closed candles for {SYMBOL} ({TIMEFRAME})")

            # --- SMC Pipeline ---
            df = run_smc_analysis(df)

            # --- Price Action Pipeline ---
            pa_results = run_price_action_analysis(df)

            if mode == "ANALYSIS":
                # Analysis-only: print last candle summary and stop
                last = df.iloc[-1]
                print(f"\n  Last Candle: Close=${float(last['close']):,.2f}")
                print(f"  SMC columns computed: {len(df.columns)}")
                print(f"  PA Patterns detected: {list(pa_results.keys())}")
                break

            # --- Engine Pipeline (Paper mode only) ---
            if mode == "PAPER":
                balance = paper_engine.account.balance
                current_exposure = sum(
                    position.entry_price * position.size
                    for position in paper_engine.open_positions
                )
            else:
                balances = market_data.client.get_futures_balance()
                usdt = next((item for item in (balances or []) if item.get("asset") == "USDT"), None)
                if usdt is None:
                    raise RuntimeError("Cannot read Binance USDⓈ-M USDT balance; live trading stopped.")
                balance = float(usdt.get("availableBalance", usdt.get("balance", 0)))
                positions = market_data.client.get_futures_position(SYMBOL)
                if positions is None:
                    raise RuntimeError("Cannot read current Binance futures positions; live trading stopped.")
                current_exposure = sum(
                    abs(float(item.get("positionAmt", 0))) * float(item.get("markPrice", 0))
                    for item in positions
                )
                if balance <= 0:
                    raise RuntimeError("Binance available USDT balance is zero; live trading stopped.")
            df = run_engine_pipeline(
                df,
                account_balance=balance,
                current_exposure=current_exposure,
                exchange_limits=exchange_limits,
            )

            # --- Paper or live execution ---
            if mode == "PAPER":
                run_paper_trading_cycle(df, paper_engine, pa_results)
                paper_engine.print_summary()
            elif mode in {"DEMO", "LIVE"}:
                latest = df.iloc[-1]
                candle_id = str(latest.get("open_time", df.index[-1]))
                execution_mode = mode.lower()
                if was_processed(candle_id, mode=execution_mode):
                    logger.info("%s candle %s was already processed; skipping.", mode, candle_id)
                else:
                    if bool(latest.get("trade_allowed", False)) and latest.get("signal") in {"BUY", "SELL"}:
                        live_executor.open_bracket(
                            symbol=SYMBOL,
                            side="BUY" if latest["signal"] == "BUY" else "SELL",
                            quantity=float(latest["position_size"]),
                            entry_price=float(latest["close"]),
                            stop_loss=float(latest["stop_loss"]),
                            take_profit=float(latest["take_profit"]),
                        )
                    else:
                        logger.info("No confirmed, risk-approved %s entry on the latest closed candle.", mode)
                    mark_processed(candle_id, mode=execution_mode)

            if not args.loop:
                break

            # --- Wait for next candle close ---
            tf_seconds = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600, "4h": 14400}.get(TIMEFRAME, 900)
            print(f"\n  Waiting {tf_seconds//60} minutes for next candle close...\n")
            time.sleep(tf_seconds)

    except KeyboardInterrupt:
        print("\n\n  Interrupted by user.")
    finally:
        if paper_engine and paper_engine.closed_trades:
            print("\n" + "=" * 65)
            print("  FINAL PERFORMANCE REPORT")
            print("=" * 65)
            print_performance_report(paper_engine)


if __name__ == "__main__":
    main()
