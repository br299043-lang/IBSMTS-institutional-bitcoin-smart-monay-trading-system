"""
=========================================================
IBSMTS - Institutional Wallet Manager
Version: 5.0
=========================================================
"""

from __future__ import annotations

from typing import Dict

from trading.account_manager import AccountManager
from utils.logger import get_logger

logger = get_logger("WALLET_MANAGER")


class WalletManager:
    """
    Institutional Wallet Manager

    Responsibilities
    ----------------
    - Wallet Balance
    - Available Balance
    - Margin Balance
    - Unrealized PnL
    - Equity
    - Capital Statistics

    Future Ready
    ------------
    - Daily Equity
    - Deposit History
    - Withdrawal History
    - Wallet Analytics
    - Portfolio Allocation
    """

    def __init__(self):

        self.account = AccountManager()

    # =====================================================
    # Wallet Balance
    # =====================================================

    def wallet_balance(self) -> float:
        """
        Get Wallet Balance.
        """

        return self.account.get_wallet_balance()

    # =====================================================
    # Available Balance
    # =====================================================

    def available_balance(self) -> float:
        """
        Get Available Balance.
        """

        return self.account.get_available_balance()

    # =====================================================
    # Margin Balance
    # =====================================================

    def margin_balance(self) -> float:
        """
        Get Margin Balance.
        """

        return self.account.get_margin_balance()

    # =====================================================
    # Unrealized Profit
    # =====================================================

    def unrealized_pnl(self) -> float:
        """
        Get Unrealized Profit/Loss.
        """

        return self.account.get_unrealized_pnl()

    # =====================================================
    # Total Equity
    # =====================================================

    def total_equity(self) -> float:
        """
        Wallet Equity.

        Equity = Wallet Balance + Unrealized PnL
        """

        return (

            self.wallet_balance()

            +

            self.unrealized_pnl()

        )

    # =====================================================
    # Free Capital
    # =====================================================

    def free_capital(self) -> float:
        """
        Capital Available for Trading.
        """

        return self.available_balance()

    # =====================================================
    # Used Margin
    # =====================================================

    def used_margin(self) -> float:
        """
        Margin Currently Used.
        """

        return (

            self.margin_balance()

            -

            self.available_balance()

        )

    # =====================================================
    # Wallet Summary
    # =====================================================

    def wallet_summary(self) -> Dict:
        """
        Generate Wallet Summary.
        """

        summary = {

            "wallet_balance":
                self.wallet_balance(),

            "available_balance":
                self.available_balance(),

            "margin_balance":
                self.margin_balance(),

            "unrealized_pnl":
                self.unrealized_pnl(),

            "equity":
                self.total_equity(),

            "used_margin":
                self.used_margin(),

            "free_capital":
                self.free_capital()

        }

        logger.info(
            "Wallet Summary Generated."
        )

        return summary

    # =====================================================
    # Future Features
    # =====================================================

    def daily_equity(self):

        raise NotImplementedError

    def deposit_history(self):

        raise NotImplementedError

    def withdrawal_history(self):

        raise NotImplementedError

    def wallet_statistics(self):

        raise NotImplementedError

    def portfolio_allocation(self):

        raise NotImplementedError