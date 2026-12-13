"""Binance USD-M Futures client; environment is explicit and defaults to testnet."""

from binance.client import Client
from binance.exceptions import BinanceAPIException

from config import BINANCE_API_KEY, BINANCE_API_SECRET, USE_TESTNET
from utils.logger import get_logger

logger = get_logger("BINANCE")

TESTNET_FUTURES_URL = "https://testnet.binancefuture.com/fapi"
PRODUCTION_FUTURES_URL = "https://fapi.binance.com/fapi"


class BinanceClient:
    """Client for market data and account calls on selected USD-M endpoint."""

    def __init__(self):
        self.client = Client(BINANCE_API_KEY, BINANCE_API_SECRET)
        self.client.FUTURES_URL = TESTNET_FUTURES_URL if USE_TESTNET else PRODUCTION_FUTURES_URL
        logger.info("Binance USD-M endpoint selected: %s", "TESTNET" if USE_TESTNET else "PRODUCTION")

    def ping(self):
        try:
            self.client.ping()
            return True
        except Exception as error:
            logger.error("Connection failed: %s", error)
            return False

    def get_server_time(self):
        try:
            return self.client.get_server_time()
        except BinanceAPIException as error:
            logger.error("Could not get server time: %s", error)
            return None

    def get_symbol_price(self, symbol="BTCUSDT"):
        try:
            return float(self.client.get_symbol_ticker(symbol=symbol)["price"])
        except Exception as error:
            logger.error("Could not get price for %s: %s", symbol, error)
            return None

    def get_futures_balance(self):
        try:
            return self.client.futures_account_balance()
        except Exception as error:
            logger.error("Could not get futures balance: %s", error)
            return None

    def get_futures_usdt_balance(self):
        """Return total USDT wallet balance, or None if unavailable."""
        balances = self.get_futures_balance()
        if balances is None:
            return None
        for item in balances:
            if item.get("asset") == "USDT":
                return float(item.get("balance", 0))
        return None

    def get_futures_symbol_limits(self, symbol="BTCUSDT"):
        from data.exchange_limits import get_futures_symbol_limits
        return get_futures_symbol_limits(self.client, symbol)

    def get_futures_position(self, symbol="BTCUSDT"):
        try:
            return self.client.futures_position_information(symbol=symbol)
        except Exception as error:
            logger.error("Could not get futures position: %s", error)
            return None
