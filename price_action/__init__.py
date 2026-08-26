"""
IBSMTS - Price Action Suite
Version: 1.0

Comprehensive Price Action analysis module including Candlestick and Chart Patterns.
"""

from price_action.candlestick import (
    DojiDetector,
    HammerDetector,
    HangingManDetector,
    MarubozuDetector,
    PinBarDetector,
    ShootingStarDetector,
    SpinningTopDetector,
)
from price_action.chart_patterns import (
    DoubleBottomDetector,
    DoubleTopDetector,
    FlagDetector,
    HeadShouldersDetector,
    InverseHeadShouldersDetector,
    PennantDetector,
    TriangleDetector,
    WedgeDetector,
)
from price_action.chart_patterns.utils.pattren_scanner import PatternScanner

__all__ = [
    # Candlestick
    "DojiDetector",
    "HammerDetector",
    "HangingManDetector",
    "MarubozuDetector",
    "PinBarDetector",
    "ShootingStarDetector",
    "SpinningTopDetector",
    # Chart Patterns
    "DoubleTopDetector",
    "DoubleBottomDetector",
    "HeadShouldersDetector",
    "InverseHeadShouldersDetector",
    "TriangleDetector",
    "WedgeDetector",
    "FlagDetector",
    "PennantDetector",
    # Scanner
    "PatternScanner",
]
