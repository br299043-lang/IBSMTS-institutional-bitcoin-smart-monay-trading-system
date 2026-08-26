"""
IBSMTS - Price Action Chart Patterns

Central exports for chart-pattern detectors.
"""

from .double_top import DoubleTopDetector, detect_double_top
from .double_bottom import DoubleBottomDetector, detect_double_bottom
from .head_shoulders import HeadShouldersDetector, detect_head_shoulders
from .inverse_head_shoulders import (
    InverseHeadShouldersDetector,
    detect_inverse_head_shoulders,
)
from .triangle import TriangleDetector, detect_triangle
from .wedge import WedgeDetector, detect_wedge
from .flag import FlagDetector, detect_flag
from .pennant import PennantDetector, detect_pennant


__all__ = [
    # Detectors
    "DoubleTopDetector",
    "DoubleBottomDetector",
    "HeadShouldersDetector",
    "InverseHeadShouldersDetector",
    "TriangleDetector",
    "WedgeDetector",
    "FlagDetector",
    "PennantDetector",

    # Convenience functions
    "detect_double_top",
    "detect_double_bottom",
    "detect_head_shoulders",
    "detect_inverse_head_shoulders",
    "detect_triangle",
    "detect_wedge",
    "detect_flag",
    "detect_pennant",
]