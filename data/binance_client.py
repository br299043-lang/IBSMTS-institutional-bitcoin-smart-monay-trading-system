"""
=========================================================
IBSMTS - Institutional Bitcoin Smart Money Trading System
Professional Binance Futures Client
Version: 1.0
=========================================================
"""

from binance.client import Client
from binance.exceptions import BinanceAPIException

from config import (
    BINANCE_API_KEY,
    BINANCE_API_SECRET,
    USE_TESTNET,
)

from utils.logger import get_logger


logger = get_logger("BINANCE")


class BinanceClient:
    """
    Professional Binance Futures Client
    """

    def __init__(self):
        self.client = Client(
            BINANCE_API_KEY,
            BINANCE_API_SECRET,
        )

        if USE_TESTNET:
            self.client.FUTURES_URL = "https://testnet.binancefuture.com/fapi"

        logger.info("Binance client initialized.")

    def ping(self):
        """
        Check Binance connection.
        """
        try:
            self.client.ping()
            logger.info("Binance connection successful.")
            return True

        except Exception as e:
            logger.error(f"Connection failed: {e}")
            return False

    def get_server_time(self):
        """
        Get Binance server time.
        """
        try:
            return self.client.get_server_time()

        except BinanceAPIException as e:
            logger.error(e)
            return None

    def get_symbol_price(self, symbol="BTCUSDT"):
        """
        Get latest symbol price.
        """
        try:
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            return float(ticker["price"])

        except Exception as e:
            logger.error(e)
            return None

    def get_futures_balance(self):
        """
        Get Futures account balance.
        """
        try:
            return self.client.futures_account_balance()

        except Exception as e:
            logger.error(e)
            return None

    def create_futures_order(
        self,
        symbol,
        side,
        quantity,
        order_type="MARKET",
        time_in_force="GTC",
        price=None,
        reduce_only=False,
        close_position=False,
        position_side="BOTH",
    ):
        """
        Create a Binance Futures order.
        """
        try:
            order_params = {
                "symbol": symbol,
                "side": side,
                "type": order_type,
                "quantity": quantity,
                "reduceOnly": reduce_only,
                "closePosition": close_position,
                "positionSide": position_side,
            }

            if price is not None:
                order_params["price"] = price
                order_params["timeInForce"] = time_in_force

            order = self.client.futures_create_order(**order_params)
            logger.info(f"Futures order created: {order}")
            return order

        except BinanceAPIException as e:
            logger.error(f"Binance API order error: {e}")
            return None

        except Exception as e:
            logger.error(f"Order creation failed: {e}")
            return None

    def get_futures_position(self, symbol="BTCUSDT"):
        """
        Get current Futures position information for a symbol.
        """
        try:
            return self.client.futures_position_information(symbol=symbol)

        except Exception as e:
            logger.error(e)
            return None