"""
=========================================================
IBSMTS - Institutional Performance Report Generator
Version: 5.0
=========================================================
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from reports.statistics import StatisticsEngine
from reports.trade_report import TradeReport
from utils.logger import get_logger

logger = get_logger("PERFORMANCE_REPORT")


class PerformanceReport:
    """Institutional Multi-Format Performance Report Generator.

    Generates Markdown, HTML visual dashboards, JSON summaries, and
    formatted ASCII text summaries for backtested and live trade logs.
    """

    def __init__(
        self,
        trades: Union[pd.DataFrame, List[Dict[str, Any]], TradeReport],
        initial_capital: float = 10000.0,
    ) -> None:
        """Initialize Performance Report Generator."""
        if isinstance(trades, TradeReport):
            self.trades_df = trades.to_dataframe()
        elif isinstance(trades, pd.DataFrame):
            self.trades_df = trades.copy()
        elif isinstance(trades, list):
            self.trades_df = pd.DataFrame(trades)
        else:
            self.trades_df = pd.DataFrame()

        self.stats_engine = StatisticsEngine(initial_capital=initial_capital)
        self.stats = self.stats_engine.calculate(self.trades_df)

    def generate_markdown(self) -> str:
        """Generate formatted GitHub Markdown performance report."""
        s = self.stats
        r = s.get("r_multiples", {})
        long_s = s.get("long_trades", {})
        short_s = s.get("short_trades", {})

        md = f"""# IBSMTS - Institutional Performance Report

**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Initial Capital**: ${self.stats_engine.initial_capital:,.2f}  
**Total Trades**: {s['total_trades']}  

---

## 1. Executive Summary

| Metric | Value | Metric | Value |
| :--- | :--- | :--- | :--- |
| **Net Profit** | **${s['net_profit']:,.2f}** | **Return on Capital** | **{s['return_on_capital_pct']}%** |
| **Win Rate** | **{s['win_rate_pct']}%** | **Profit Factor** | **{s['profit_factor']}** |
| **Gross Profit** | ${s['gross_profit']:,.2f} | **Gross Loss** | ${s['gross_loss']:,.2f} |
| **Winning Trades** | {s['winning_trades']} | **Losing Trades** | {s['losing_trades']} |
| **Average Win** | ${s['average_win']:,.2f} | **Average Loss** | ${s['average_loss']:,.2f} |
| **Win/Loss Ratio** | {s['win_loss_ratio']} | **Expectancy** | ${s['expectancy']:,.2f} |

---

## 2. Risk & Drawdown Analytics

| Risk Metric | Value | Description |
| :--- | :--- | :--- |
| **Max Drawdown ($)** | ${s['max_drawdown_dollars']:,.2f} | Peak-to-trough dollar decline |
| **Max Drawdown (%)** | {s['max_drawdown_pct']}% | Peak-to-trough percentage decline |
| **Average Drawdown** | {s['avg_drawdown_pct']}% | Mean depth of drawdown periods |
| **Sharpe Ratio** | {s['sharpe_ratio']} | Risk-adjusted excess return |
| **Sortino Ratio** | {s['sortino_ratio']} | Downside-risk adjusted return |
| **Calmar Ratio** | {s['calmar_ratio']} | Net return / Max drawdown ratio |
| **Max Consecutive Wins** | {s['max_consecutive_wins']} | Longest winning streak |
| **Max Consecutive Losses**| {s['max_consecutive_losses']} | Longest losing streak |

---

## 3. Directional & Setup Breakdown

| Category | Trades | Win Rate | Net PnL |
| :--- | :--- | :--- | :--- |
| **Long Trades** | {long_s.get('count', 0)} | {long_s.get('win_rate', 0.0)}% | ${long_s.get('pnl', 0.0):,.2f} |
| **Short Trades**| {short_s.get('count', 0)} | {short_s.get('win_rate', 0.0)}% | ${short_s.get('pnl', 0.0):,.2f} |
"""
        if r.get("available"):
            md += f"""
---

## 4. R-Multiple Analysis

- **Total R Earned**: {r.get('total_r')}R
- **Average R per Trade**: {r.get('average_r')}R
- **Best Trade**: {r.get('max_r')}R
- **Worst Trade**: {r.get('min_r')}R
"""
        return md

    def generate_html(self, filepath: Optional[Union[str, Path]] = None) -> str:
        """Generate standalone styled HTML visual dashboard."""
        s = self.stats
        pnl_color = "#10b981" if s["net_profit"] >= 0 else "#ef4444"

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>IBSMTS Performance Report</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 24px; }}
        .container {{ max-width: 1000px; margin: 0 auto; }}
        .header {{ border-bottom: 2px solid #334155; padding-bottom: 16px; margin-bottom: 24px; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 24px; }}
        .card {{ background: #1e293b; border-radius: 8px; padding: 16px; border: 1px solid #334155; }}
        .card h4 {{ margin: 0 0 8px 0; color: #94a3b8; font-size: 13px; text-transform: uppercase; }}
        .card .val {{ font-size: 24px; font-weight: bold; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 16px; background: #1e293b; border-radius: 8px; overflow: hidden; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #334155; }}
        th {{ background: #0f172a; color: #94a3b8; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>IBSMTS Institutional Performance Report</h2>
            <p style="color: #94a3b8;">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        <div class="grid">
            <div class="card"><h4>Net Profit</h4><div class="val" style="color: {pnl_color};">${s['net_profit']:,.2f}</div></div>
            <div class="card"><h4>Win Rate</h4><div class="val" style="color: #38bdf8;">{s['win_rate_pct']}%</div></div>
            <div class="card"><h4>Profit Factor</h4><div class="val">{s['profit_factor']}</div></div>
            <div class="card"><h4>Max Drawdown</h4><div class="val" style="color: #f43f5e;">{s['max_drawdown_pct']}%</div></div>
            <div class="card"><h4>Sharpe Ratio</h4><div class="val">{s['sharpe_ratio']}</div></div>
            <div class="card"><h4>Total Trades</h4><div class="val">{s['total_trades']}</div></div>
        </div>
        <h3>Summary Statistics</h3>
        <table>
            <tr><th>Metric</th><th>Value</th><th>Metric</th><th>Value</th></tr>
            <tr><td>Gross Profit</td><td>${s['gross_profit']:,.2f}</td><td>Gross Loss</td><td>${s['gross_loss']:,.2f}</td></tr>
            <tr><td>Average Win</td><td>${s['average_win']:,.2f}</td><td>Average Loss</td><td>${s['average_loss']:,.2f}</td></tr>
            <tr><td>Expectancy</td><td>${s['expectancy']:,.2f}</td><td>Win/Loss Ratio</td><td>{s['win_loss_ratio']}</td></tr>
            <tr><td>Max Win Streak</td><td>{s['max_consecutive_wins']}</td><td>Max Loss Streak</td><td>{s['max_consecutive_losses']}</td></tr>
            <tr><td>Sortino Ratio</td><td>{s['sortino_ratio']}</td><td>Calmar Ratio</td><td>{s['calmar_ratio']}</td></tr>
        </table>
    </div>
</body>
</html>
"""
        if filepath is not None:
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(html)
            logger.info(f"Saved HTML performance report to: {filepath}")

        return html

    def save_all(self, output_dir: Union[str, Path] = "reports/output", base_name: str = "performance_report") -> Dict[str, Path]:
        """Save Markdown, HTML, and JSON reports to output folder."""
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        md_file = out_path / f"{base_name}.md"
        html_file = out_path / f"{base_name}.html"
        json_file = out_path / f"{base_name}.json"

        with open(md_file, "w", encoding="utf-8") as f:
            f.write(self.generate_markdown())

        self.generate_html(html_file)

        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(self.stats, f, indent=2)

        logger.info(f"Generated all performance reports in: {out_path}")
        return {"markdown": md_file, "html": html_file, "json": json_file}
