"""
=========================================================
IBSMTS - Institutional Bitcoin Smart Money Trading System
Configuration File
=========================================================
"""

from pathlib import Path
from dotenv import load_dotenv
import os

# =========================================================
# PROJECT PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "ibsmts.log"
DATA_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

# =========================================================
# LOAD ENVIRONMENT VARIABLES
# =========================================================

load_dotenv()

# =========================================================
# BINANCE API
# =========================================================

BINANCE_API_KEY = os.getenv("BINANCE_API_KEY", "")
BINANCE_API_SECRET = os.getenv("BINANCE_API_SECRET", "")

# =========================================================
# TRADING SETTINGS
# =========================================================

SYMBOL = "BTCUSDT"
TIMEFRAME = "15m"
LEVERAGE = 10
ACCOUNT_RISK_PERCENT = 1.0
USE_TESTNET = True

# =========================================================
# LOGGING
# =========================================================

PROJECT_NAME = "IBSMTS"
VERSION = "1.0.0"
LOG_LEVEL = "INFO"
DEBUG = True