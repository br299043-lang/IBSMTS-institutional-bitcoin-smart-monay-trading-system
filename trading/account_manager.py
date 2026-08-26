"""
=========================================================
IBSMTS - Institutional Account Manager
Version: 5.0
=========================================================
"""

from __future__ import annotations

from typing import Dict

from trading.binance_executor import BinanceExecutor
from utils.logger import get_logger

logger = get_logger("ACCOUNT_MANAGER")


class AccountManager:
    """
    Institutional Account Manager

    Responsibilities
    ----------------
    - Spot Account
    - Futures Account
    - Balances
    - Margin Information
    - PnL
    - Account Summary
    """

    def __init__(self):

        self.executor = BinanceExecutor()

    # =====================================================
    # Spot Account
    # =====================================================

    def get_account_info(self) -> Dict:
        """
        Get Spot Account Information.
        """

        return self.executor.get_account()

    # =====================================================
    # Futures Account
    # =====================================================

    def get_futures_account(self) -> Dict:
        """
        Get Futures Account Information.
        """

        return self.executor.get_futures_account()

    # =====================================================
    # Spot Balance
    # =====================================================

    def get_spot_balance(
        self,
        asset: str = "USDT"
    ) -> float:
        """
        Get Spot Balance.
        """

        return self.executor.get_balance(asset)

    # =====================================================
    # Futures Balance
    # =====================================================

    def get_futures_balance(
        self,
        asset: str = "USDT"
    ) -> float:
        """
        Get Futures Balance.
        """

        return self.executor.get_futures_balance(asset)

    # =====================================================
    # Available Balance
    # =====================================================

    def get_available_balance(self) -> float:
        """
        Get Available Futures Balance.
        """

        account = self.get_futures_account()

        if not account:

            return 0.0

        return float(
            account.get(
                "availableBalance",
                0.0
            )
        )

    # =====================================================
    # Margin Balance
    # =====================================================

    def get_margin_balance(self) -> float:
        """
        Get Margin Balance.
        """

        account = self.get_futures_account()

        if not account:

            return 0.0

        return float(
            account.get(
                "totalMarginBalance",
                0.0
            )
        )

    # =====================================================
    # Wallet Balance
    # =====================================================

    def get_wallet_balance(self) -> float:
        """
        Get Futures Wallet Balance.
        """

        account = self.get_futures_account()

        if not account:

            return 0.0

        return float(
            account.get(
                "totalWalletBalance",
                0.0
            )
        )

    # =====================================================
    # Unrealized PnL
    # =====================================================

    def get_unrealized_pnl(self) -> float:
        """
        Get Unrealized Profit/Loss.
        """

        account = self.get_futures_account()

        if not account:

            return 0.0

        return float(
            account.get(
                "totalUnrealizedProfit",
                0.0
            )
        )

    # =====================================================
    # Position Count
    # =====================================================

    def get_position_count(self) -> int:
        """
        Count Open Positions.
        """

        positions = self.executor.get_futures_positions()

        active = [

            position

            for position in positions

            if float(position["positionAmt"]) != 0

        ]

        return len(active)

    # =====================================================
    # Can Trade
    # =====================================================

    def can_trade(self) -> bool:
        """
        Check Trading Permission.
        """

        status = self.executor.get_account_status()

        return status.get(
            "can_trade",
            False
        )

    # =====================================================
    # Account Summary
    # =====================================================

    def account_summary(self) -> Dict:
        """
        Generate Complete Account Summary.
        """

        summary = {

            "wallet_balance":
                self.get_wallet_balance(),

            "available_balance":
                self.get_available_balance(),

            "margin_balance":
                self.get_margin_balance(),

            "unrealized_pnl":
                self.get_unrealized_pnl(),

            "positions":
                self.get_position_count(),

            "can_trade":
                self.can_trade()

        }

        logger.info(
            "Account Summary Generated."
        )

        return summary

    # =====================================================
    # Future Features
    # =====================================================

    def daily_profit(self):

        raise NotImplementedError

    def daily_loss(self):

        raise NotImplementedError

    def maximum_drawdown(self):

        raise NotImplementedError

    def account_statistics(self):

        raise NotImplementedError

    def account_health(self):

        raise NotImplementedError