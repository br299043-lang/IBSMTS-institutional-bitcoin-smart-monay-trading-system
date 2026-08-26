"""
=========================================================
IBSMTS - Institutional Order Manager
Version: 5.0
=========================================================
"""

from __future__ import annotations

from typing import Dict, List

from trading.binance_executor import BinanceExecutor
from utils.logger import get_logger

logger = get_logger("ORDER_MANAGER")


class OrderManager:
    """
    Institutional Order Manager

    Responsibilities
    ----------------
    - Spot Orders
    - Futures Orders
    - Cancel Orders
    - Order Status
    - Open Orders
    """

    def __init__(self):

        self.executor = BinanceExecutor()

    # =====================================================
    # Spot Market Order
    # =====================================================

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
    ) -> Dict:

        logger.info(
            f"Spot Market Order | {side} {quantity} {symbol}"
        )

        return self.executor.safe_market_order(
            symbol,
            side,
            quantity,
        )

    # =====================================================
    # Spot Limit Order
    # =====================================================

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
    ) -> Dict:

        logger.info(
            f"Spot Limit Order | {side} {quantity} {symbol}"
        )

        return self.executor.safe_limit_order(
            symbol,
            side,
            quantity,
            price,
        )

    # =====================================================
    # Futures Market Order
    # =====================================================

    def place_futures_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
    ) -> Dict:

        logger.info(
            f"Futures Market Order | {side} {quantity} {symbol}"
        )

        return self.executor.safe_futures_market_order(
            symbol,
            side,
            quantity,
        )

    # =====================================================
    # Futures Limit Order
    # =====================================================

    def place_futures_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
    ) -> Dict:

        logger.info(
            f"Futures Limit Order | {side} {quantity} {symbol}"
        )

        return self.executor.safe_futures_limit_order(
            symbol,
            side,
            quantity,
            price,
        )

    # =====================================================
    # Cancel Order
    # =====================================================

    def cancel_order(
        self,
        symbol: str,
        order_id: int,
    ) -> Dict:

        logger.info(
            f"Cancelling Order {order_id}"
        )

        return self.executor.safe_cancel_order(
            symbol,
            order_id,
        )

    # =====================================================
    # Open Orders
    # =====================================================

    def get_open_orders(
        self,
        symbol: str,
    ) -> List[Dict]:

        return self.executor.get_open_orders(symbol)

    # =====================================================
    # Order History
    # =====================================================

    def get_order_history(
        self,
        symbol: str,
    ) -> List[Dict]:

        return self.executor.get_all_orders(symbol)

    # =====================================================
    # Order Status
    # =====================================================

    def get_order_status(
        self,
        symbol: str,
        order_id: int,
    ) -> Dict:

        return self.executor.get_order(
            symbol,
            order_id,
        )

    # =====================================================
    # Validation
    # =====================================================

    def validate_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float | None = None,
    ) -> bool:

        return self.executor.validate_order(
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
        )

    # =====================================================
    # Health Check
    # =====================================================

    def health_check(self) -> Dict:

        return self.executor.health_check()

    # =====================================================
    # Future Features
    # =====================================================

    def modify_order(self):

        raise NotImplementedError

    def emergency_close_all(self):

        raise NotImplementedError

    def reduce_only_order(self):

        raise NotImplementedError

    def trailing_stop_order(self):

        raise NotImplementedError

    def oco_order(self):

        raise NotImplementedError

    def batch_orders(self):

        raise NotImplementedError