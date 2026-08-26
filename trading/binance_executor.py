"""
=========================================================
IBSMTS - Binance Executor
Version: 5.0 (Institutional)
=========================================================
"""

from __future__ import annotations

from typing import Dict, List, Optional

from binance.client import Client
from binance.exceptions import BinanceAPIException

from config.api_keys import API_KEY, API_SECRET, TESTNET
from utils.logger import get_logger

logger = get_logger("BINANCE_EXECUTOR")


class BinanceExecutor:
    """
    =========================================================
    Institutional Binance Executor

    Responsibilities
    ---------------------------------------------------------
    • Connect to Binance
    • Verify Connection
    • Account Information
    • Balance Information
    • Exchange Information
    • Symbol Price
    • Order Execution
    • Futures Trading
    =========================================================
    """

    def __init__(self):

        self.client = None

        self.connect()

    # =====================================================
    # Connection
    # =====================================================

    def connect(self) -> None:
        """
        Connect to Binance.
        """

        try:

            self.client = Client(
                API_KEY,
                API_SECRET,
                testnet=TESTNET
            )

            logger.info(
                "Binance Client Initialized Successfully."
            )

        except Exception as error:

            logger.exception(error)

            raise

    # =====================================================
    # Ping
    # =====================================================

    def ping(self) -> bool:
        """
        Check Binance Connection.
        """

        try:

            self.client.ping()

            logger.info(
                "Binance Connection Successful."
            )

            return True

        except Exception as error:

            logger.exception(error)

            return False

    # =====================================================
    # Server Time
    # =====================================================

    def get_server_time(self) -> Dict:
        """
        Get Binance Server Time.
        """

        try:

            server_time = self.client.get_server_time()

            logger.info(
                "Server Time Retrieved."
            )

            return server_time

        except Exception as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Exchange Information
    # =====================================================

    def get_exchange_info(self) -> Dict:
        """
        Get Exchange Information.
        """

        try:

            info = self.client.get_exchange_info()

            logger.info(
                "Exchange Information Retrieved."
            )

            return info

        except Exception as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Symbol Price
    # =====================================================

    def get_symbol_price(
        self,
        symbol: str
    ) -> float:
        """
        Get Current Symbol Price.
        """

        try:

            ticker = self.client.get_symbol_ticker(
                symbol=symbol
            )

            return float(ticker["price"])

        except Exception as error:

            logger.exception(error)

            return 0.0

    # =====================================================
    # Account Information
    # =====================================================

    def get_account(self) -> Dict:
        """
        Get Spot Account Information.
        """

        try:

            account = self.client.get_account()

            logger.info(
                "Account Information Retrieved."
            )

            return account

        except Exception as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Asset Balance
    # =====================================================

    def get_balance(
        self,
        asset: str = "USDT"
    ) -> float:
        """
        Get Asset Balance.
        """

        try:

            balance = self.client.get_asset_balance(
                asset=asset
            )

            if balance is None:

                return 0.0

            return float(balance["free"])

        except Exception as error:

            logger.exception(error)

            return 0.0

    # =====================================================
    # Account Status
    # =====================================================

    def get_account_status(self) -> Dict:
        """
        Get Account Status.
        """

        try:

            account = self.client.get_account()

            return {

                "can_trade": account.get("canTrade"),

                "can_withdraw": account.get("canWithdraw"),

                "can_deposit": account.get("canDeposit")

            }

        except Exception as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Future Parts
    # =====================================================

    # =====================================================
    # Market Order
    # =====================================================

    def market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
    ) -> Dict:
        """
        Place Spot Market Order.
        """

        try:

            order = self.client.create_order(
                symbol=symbol,
                side=side.upper(),
                type="MARKET",
                quantity=quantity,
            )

            logger.info(
                f"Market Order Executed | "
                f"{side.upper()} {quantity} {symbol}"
            )

            return order

        except BinanceAPIException as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Limit Order
    # =====================================================

    def limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
    ) -> Dict:
        """
        Place Spot Limit Order.
        """

        try:

            order = self.client.create_order(
                symbol=symbol,
                side=side.upper(),
                type="LIMIT",
                timeInForce="GTC",
                quantity=quantity,
                price=str(price),
            )

            logger.info(
                f"Limit Order Placed | "
                f"{side.upper()} {quantity} {symbol}"
            )

            return order

        except BinanceAPIException as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Stop-Limit Order
    # =====================================================

    def stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: float,
        limit_price: float,
    ) -> Dict:
        """
        Place Stop-Limit Order.
        """

        try:

            order = self.client.create_order(
                symbol=symbol,
                side=side.upper(),
                type="STOP_LOSS_LIMIT",
                quantity=quantity,
                stopPrice=str(stop_price),
                price=str(limit_price),
                timeInForce="GTC",
            )

            logger.info(
                "Stop Limit Order Placed."
            )

            return order

        except BinanceAPIException as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Cancel Order
    # =====================================================

    def cancel_order(
        self,
        symbol: str,
        order_id: int,
    ) -> Dict:
        """
        Cancel Existing Order.
        """

        try:

            result = self.client.cancel_order(
                symbol=symbol,
                orderId=order_id,
            )

            logger.info(
                f"Order Cancelled | {order_id}"
            )

            return result

        except BinanceAPIException as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Cancel All Orders
    # =====================================================

    def cancel_all_orders(
        self,
        symbol: str,
    ) -> List[Dict]:
        """
        Cancel All Open Orders.
        """

        try:

            orders = self.client.get_open_orders(
                symbol=symbol
            )

            cancelled = []

            for order in orders:

                result = self.client.cancel_order(
                    symbol=symbol,
                    orderId=order["orderId"],
                )

                cancelled.append(result)

            logger.info(
                f"Cancelled {len(cancelled)} Orders."
            )

            return cancelled

        except BinanceAPIException as error:

            logger.exception(error)

            return []

    # =====================================================
    # Order Status
    # =====================================================

    def get_order(
        self,
        symbol: str,
        order_id: int,
    ) -> Dict:
        """
        Get Order Status.
        """

        try:

            return self.client.get_order(
                symbol=symbol,
                orderId=order_id,
            )

        except BinanceAPIException as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Open Orders
    # =====================================================

    def get_open_orders(
        self,
        symbol: str,
    ) -> List[Dict]:
        """
        Get All Open Orders.
        """

        try:

            orders = self.client.get_open_orders(
                symbol=symbol
            )

            logger.info(
                f"Open Orders: {len(orders)}"
            )

            return orders

        except BinanceAPIException as error:

            logger.exception(error)

            return []

    # =====================================================
    # All Orders
    # =====================================================

    def get_all_orders(
        self,
        symbol: str,
        limit: int = 100,
    ) -> List[Dict]:
        """
        Get Order History.
        """

        try:

            orders = self.client.get_all_orders(
                symbol=symbol,
                limit=limit,
            )

            logger.info(
                f"Retrieved {len(orders)} Orders."
            )

            return orders

        except BinanceAPIException as error:

            logger.exception(error)

            return []

    # =====================================================
    # Future (Part 3)
    # =====================================================

    # Futures Account
    # Futures Balance
    # Futures Positions
    # Futures Market Orders
    # Futures Limit Orders
    # Leverage
    # Margin Type


    # Part-2
    # --------
    # Market Order
    # Limit Order
    # Stop Order
    # Cancel Order
    # Open Orders
    # Order Status
 
        # =====================================================
    # Futures Account Information
    # =====================================================

    def get_futures_account(self) -> Dict:
        """
        Get Futures Account Information.
        """

        try:

            account = self.client.futures_account()

            logger.info(
                "Futures Account Retrieved."
            )

            return account

        except BinanceAPIException as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Futures Balance
    # =====================================================

    def get_futures_balance(
        self,
        asset: str = "USDT"
    ) -> float:
        """
        Get Futures Asset Balance.
        """

        try:

            balances = self.client.futures_account_balance()

            for balance in balances:

                if balance["asset"] == asset:

                    return float(balance["balance"])

            return 0.0

        except BinanceAPIException as error:

            logger.exception(error)

            return 0.0

    # =====================================================
    # Futures Positions
    # =====================================================

    def get_futures_positions(
        self,
        symbol: str = None
    ) -> List[Dict]:
        """
        Get Futures Positions.
        """

        try:

            positions = self.client.futures_position_information()

            if symbol:

                positions = [

                    p for p in positions

                    if p["symbol"] == symbol

                ]

            logger.info(
                f"Retrieved {len(positions)} Futures Positions."
            )

            return positions

        except BinanceAPIException as error:

            logger.exception(error)

            return []

    # =====================================================
    # Futures Market Order
    # =====================================================

    def futures_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
    ) -> Dict:
        """
        Place Futures Market Order.
        """

        try:

            order = self.client.futures_create_order(

                symbol=symbol,

                side=side.upper(),

                type="MARKET",

                quantity=quantity,

            )

            logger.info(
                f"Futures Market Order | "
                f"{side.upper()} {quantity} {symbol}"
            )

            return order

        except BinanceAPIException as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Futures Limit Order
    # =====================================================

    def futures_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
    ) -> Dict:
        """
        Place Futures Limit Order.
        """

        try:

            order = self.client.futures_create_order(

                symbol=symbol,

                side=side.upper(),

                type="LIMIT",

                quantity=quantity,

                price=str(price),

                timeInForce="GTC"

            )

            logger.info(
                "Futures Limit Order Placed."
            )

            return order

        except BinanceAPIException as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Change Leverage
    # =====================================================

    def change_leverage(
        self,
        symbol: str,
        leverage: int,
    ) -> Dict:
        """
        Change Futures Leverage.
        """

        try:

            result = self.client.futures_change_leverage(

                symbol=symbol,

                leverage=leverage

            )

            logger.info(
                f"Leverage Changed -> {leverage}x"
            )

            return result

        except BinanceAPIException as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Change Margin Type
    # =====================================================

    def change_margin_type(
        self,
        symbol: str,
        margin_type: str = "ISOLATED",
    ) -> Dict:
        """
        Change Futures Margin Type.

        margin_type:
        - ISOLATED
        - CROSSED
        """

        try:

            result = self.client.futures_change_margin_type(

                symbol=symbol,

                marginType=margin_type.upper()

            )

            logger.info(
                f"Margin Type -> {margin_type}"
            )

            return result

        except BinanceAPIException as error:

            logger.exception(error)

            return {}

    # =====================================================
    # Position Risk
    # =====================================================

    def get_position_risk(
        self,
        symbol: str = None
    ) -> List[Dict]:
        """
        Get Futures Position Risk.
        """

        try:

            risk = self.client.futures_position_information()

            if symbol:

                risk = [

                    r for r in risk

                    if r["symbol"] == symbol

                ]

            logger.info(
                "Position Risk Retrieved."
            )

            return risk

        except BinanceAPIException as error:

            logger.exception(error)

            return []


    # Part-3
    # --------
    # Futures Account
    # Futures Positions
    # Futures Orders
    # Leverage
    # Margin
     
    # =====================================================
    # Utilities
    # =====================================================

    def is_connected(self) -> bool:
        """
        Check if Binance connection is alive.
        """

        try:

            self.client.ping()
            return True

        except Exception:

            return False

    # =====================================================
    # Symbol Validation
    # =====================================================

    def symbol_exists(
        self,
        symbol: str
    ) -> bool:
        """
        Check whether symbol exists on Binance.
        """

        try:

            exchange = self.client.get_exchange_info()

            symbols = {

                item["symbol"]

                for item in exchange["symbols"]

            }

            return symbol.upper() in symbols

        except Exception as error:

            logger.exception(error)

            return False

    # =====================================================
    # Current Price
    # =====================================================

    def get_price(
        self,
        symbol: str
    ) -> float:
        """
        Get current market price.
        """

        try:

            ticker = self.client.get_symbol_ticker(
                symbol=symbol
            )

            return float(
                ticker["price"]
            )

        except Exception as error:

            logger.exception(error)

            return 0.0

    # =====================================================
    # Minimum Quantity
    # =====================================================

    def get_min_quantity(
        self,
        symbol: str
    ) -> float:
        """
        Get minimum tradable quantity.
        """

        try:

            info = self.client.get_symbol_info(symbol)

            for item in info["filters"]:

                if item["filterType"] == "LOT_SIZE":

                    return float(
                        item["minQty"]
                    )

            return 0.0

        except Exception as error:

            logger.exception(error)

            return 0.0

    # =====================================================
    # Tick Size
    # =====================================================

    def get_tick_size(
        self,
        symbol: str
    ) -> float:
        """
        Get price tick size.
        """

        try:

            info = self.client.get_symbol_info(symbol)

            for item in info["filters"]:

                if item["filterType"] == "PRICE_FILTER":

                    return float(
                        item["tickSize"]
                    )

            return 0.0

        except Exception as error:

            logger.exception(error)

            return 0.0

    # =====================================================
    # Round Quantity
    # =====================================================

    def round_quantity(
        self,
        quantity: float,
        precision: int = 3
    ) -> float:
        """
        Round trading quantity.
        """

        return round(
            quantity,
            precision
        )

    # =====================================================
    # Round Price
    # =====================================================

    def round_price(
        self,
        price: float,
        precision: int = 2
    ) -> float:
        """
        Round price.
        """

        return round(
            price,
            precision
        )

    # =====================================================
    # Exchange Information Cache
    # =====================================================

    def refresh_exchange_info(self):
        """
        Refresh exchange information.
        """

        try:

            self.exchange_info = self.client.get_exchange_info()

            logger.info(
                "Exchange Info Refreshed."
            )

        except Exception as error:

            logger.exception(error)

    

    # Part-4
    # --------
    # Retry Logic
    # Validation
    # Utilities
    # Exception Handling

    # =====================================================
    # Retry Logic
    # =====================================================

    def retry_request(
        self,
        function,
        *args,
        retries: int = 3,
        delay: int = 2,
        **kwargs,
    ):
        """
        Execute Binance request with automatic retry.

        Parameters
        ----------
        function : Binance function
        retries : Maximum retry attempts
        delay : Delay between retries (seconds)
        """

        import time

        attempt = 1

        while attempt <= retries:

            try:

                result = function(
                    *args,
                    **kwargs
                )

                if attempt > 1:

                    logger.info(
                        f"Request succeeded on attempt {attempt}."
                    )

                return result

            except BinanceAPIException as error:

                logger.warning(
                    f"Binance API Error | "
                    f"Attempt {attempt}/{retries}"
                )

                logger.exception(error)

            except ConnectionError as error:

                logger.warning(
                    f"Connection Error | "
                    f"Attempt {attempt}/{retries}"
                )

                logger.exception(error)

            except TimeoutError as error:

                logger.warning(
                    f"Timeout Error | "
                    f"Attempt {attempt}/{retries}"
                )

                logger.exception(error)

            except Exception as error:

                logger.warning(
                    f"Unexpected Error | "
                    f"Attempt {attempt}/{retries}"
                )

                logger.exception(error)

            if attempt < retries:

                logger.info(
                    f"Retrying in {delay} seconds..."
                )

                time.sleep(delay)

            attempt += 1

        logger.error(
            "Maximum retry attempts exceeded."
        )

        return None

    # =====================================================
    # Safe Market Order
    # =====================================================

    def safe_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
    ):
        """
        Execute Market Order using Retry Logic.
        """

        return self.retry_request(

            self.market_order,

            symbol,

            side,

            quantity,

        )

    # =====================================================
    # Safe Limit Order
    # =====================================================

    def safe_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
    ):
        """
        Execute Limit Order using Retry Logic.
        """

        return self.retry_request(

            self.limit_order,

            symbol,

            side,

            quantity,

            price,

        )

    # =====================================================
    # Safe Futures Market Order
    # =====================================================

    def safe_futures_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
    ):
        """
        Execute Futures Market Order using Retry Logic.
        """

        return self.retry_request(

            self.futures_market_order,

            symbol,

            side,

            quantity,

        )

    # =====================================================
    # Safe Futures Limit Order
    # =====================================================

    def safe_futures_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
    ):
        """
        Execute Futures Limit Order using Retry Logic.
        """

        return self.retry_request(

            self.futures_limit_order,

            symbol,

            side,

            quantity,

            price,

        )

    # =====================================================
    # Safe Cancel Order
    # =====================================================

    def safe_cancel_order(
        self,
        symbol: str,
        order_id: int,
    ):
        """
        Cancel Order using Retry Logic.
        """

        return self.retry_request(

            self.cancel_order,

            symbol,

            order_id,

        )

        # =====================================================
    # Validation
    # =====================================================

    def validate_symbol(
        self,
        symbol: str,
    ) -> bool:
        """
        Validate trading symbol.
        """

        if not symbol:

            logger.error("Symbol is empty.")

            return False

        if not self.symbol_exists(symbol):

            logger.error(f"Invalid Symbol: {symbol}")

            return False

        return True

    # =====================================================
    # Validate Side
    # =====================================================

    def validate_side(
        self,
        side: str,
    ) -> bool:
        """
        Validate BUY / SELL side.
        """

        if side.upper() not in ["BUY", "SELL"]:

            logger.error(f"Invalid Side: {side}")

            return False

        return True

    # =====================================================
    # Validate Quantity
    # =====================================================

    def validate_quantity(
        self,
        symbol: str,
        quantity: float,
    ) -> bool:
        """
        Validate order quantity.
        """

        if quantity <= 0:

            logger.error(
                "Quantity must be greater than zero."
            )

            return False

        minimum = self.get_min_quantity(symbol)

        if quantity < minimum:

            logger.error(

                f"Quantity below minimum "
                f"({minimum})"

            )

            return False

        return True

    # =====================================================
    # Validate Price
    # =====================================================

    def validate_price(
        self,
        price: float,
    ) -> bool:
        """
        Validate price.
        """

        if price <= 0:

            logger.error(
                "Invalid Price."
            )

            return False

        return True

    # =====================================================
    # Validate Leverage
    # =====================================================

    def validate_leverage(
        self,
        leverage: int,
    ) -> bool:
        """
        Binance Futures supports 1-125x.
        """

        if leverage < 1 or leverage > 125:

            logger.error(
                "Invalid Leverage."
            )

            return False

        return True

    # =====================================================
    # Validate Margin Type
    # =====================================================

    def validate_margin_type(
        self,
        margin_type: str,
    ) -> bool:
        """
        Validate margin type.
        """

        allowed = [

            "ISOLATED",

            "CROSSED"

        ]

        if margin_type.upper() not in allowed:

            logger.error(
                f"Invalid Margin Type: {margin_type}"
            )

            return False

        return True

    # =====================================================
    # Validate Complete Order
    # =====================================================

    def validate_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float | None = None,
    ) -> bool:
        """
        Validate complete order.
        """

        if not self.validate_symbol(symbol):

            return False

        if not self.validate_side(side):

            return False

        if not self.validate_quantity(

            symbol,

            quantity

        ):

            return False

        if price is not None:

            if not self.validate_price(price):

                return False

        logger.info(
            "Order Validation Passed."
        )

        return True

        # =====================================================
    # Exception Handling
    # =====================================================

    def handle_exception(
        self,
        error: Exception,
        operation: str = "Unknown"
    ) -> Dict:
        """
        Centralized Exception Handler.

        Returns a standardized error dictionary.
        """

        logger.exception(
            f"{operation} Failed: {str(error)}"
        )

        return {
            "success": False,
            "operation": operation,
            "error_type": type(error).__name__,
            "message": str(error),
        }

    # =====================================================
    # Safe Execute
    # =====================================================

    def safe_execute(
        self,
        function,
        operation: str,
        *args,
        **kwargs,
    ):
        """
        Execute any Binance function safely.
        """

        try:

            return function(
                *args,
                **kwargs
            )

        except BinanceAPIException as error:

            return self.handle_exception(
                error,
                operation
            )

        except ConnectionError as error:

            return self.handle_exception(
                error,
                operation
            )

        except TimeoutError as error:

            return self.handle_exception(
                error,
                operation
            )

        except ValueError as error:

            return self.handle_exception(
                error,
                operation
            )

        except Exception as error:

            return self.handle_exception(
                error,
                operation
            )

    # =====================================================
    # Health Check
    # =====================================================

    def health_check(self) -> Dict:
        """
        Verify Binance Executor health.
        """

        report = {

            "connected": False,
            "server_time": False,
            "exchange_info": False

        }

        try:

            report["connected"] = self.is_connected()

            if report["connected"]:

                report["server_time"] = (

                    self.get_server_time() != {}

                )

                report["exchange_info"] = (

                    self.get_exchange_info() != {}

                )

            logger.info(
                "Health Check Completed."
            )

            return report

        except Exception as error:

            logger.exception(error)

            return report

    # =====================================================
    # Close Executor
    # =====================================================

    def close(self):
        """
        Shutdown Executor.
        """

        logger.info(
            "Binance Executor Closed."
        )

        self.client = None
    
