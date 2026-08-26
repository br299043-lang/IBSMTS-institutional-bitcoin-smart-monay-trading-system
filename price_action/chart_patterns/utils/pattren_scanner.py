"""
IBSMTS - Price Action Pattern Scanner
Version: 1.0

Central scanner for Price Action pattern detectors.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any


PatternDetector = Callable[
    [Sequence[Mapping[str, Any]]],
    Mapping[str, Any],
]


class PatternScanner:
    """
    Central registry and execution layer for
    Price Action pattern detectors.
    """

    def __init__(self) -> None:

        self._detectors: dict[
            str,
            PatternDetector,
        ] = {}

    # =====================================================
    # Register Detector
    # =====================================================

    def register(
        self,
        name: str,
        detector: PatternDetector,
    ) -> None:
        """
        Register a pattern detector.
        """

        if not isinstance(name, str) or not name.strip():
            raise ValueError(
                "Pattern name must be a non-empty string."
            )

        if not callable(detector):
            raise TypeError(
                "Detector must be callable."
            )

        key = name.strip().lower()

        if key in self._detectors:
            raise ValueError(
                f"Pattern already registered: {name}"
            )

        self._detectors[key] = detector

    # =====================================================
    # Remove Detector
    # =====================================================

    def unregister(
        self,
        name: str,
    ) -> bool:
        """
        Remove a registered pattern.
        """

        key = name.strip().lower()

        if key not in self._detectors:
            return False

        del self._detectors[key]

        return True

    # =====================================================
    # List Patterns
    # =====================================================

    def list_patterns(self) -> list[str]:
        """
        Return all registered patterns.
        """

        return sorted(
            self._detectors.keys()
        )

    # =====================================================
    # Scan One Pattern
    # =====================================================

    def scan(
        self,
        name: str,
        candles: Sequence[Mapping[str, Any]],
    ) -> Mapping[str, Any]:
        """
        Run one registered pattern detector.
        """

        key = name.strip().lower()

        detector = self._detectors.get(key)

        if detector is None:
            raise KeyError(
                f"Pattern not registered: {name}"
            )

        return detector(candles)

    # =====================================================
    # Scan All Patterns
    # =====================================================

    def scan_all(
        self,
        candles: Sequence[Mapping[str, Any]],
    ) -> dict[str, Mapping[str, Any]]:
        """
        Run every registered pattern detector.
        """

        results: dict[
            str,
            Mapping[str, Any],
        ] = {}

        for name, detector in self._detectors.items():

            try:

                results[name] = detector(candles)

            except Exception as error:

                results[name] = {
                    "pattern": name,
                    "detected": False,
                    "error": type(error).__name__,
                    "message": str(error),
                }

        return results

    # =====================================================
    # Detected Patterns Only
    # =====================================================

    def detected_patterns(
        self,
        candles: Sequence[Mapping[str, Any]],
    ) -> dict[str, Mapping[str, Any]]:
        """
        Return only detected patterns.
        """

        results = self.scan_all(candles)

        return {
            name: result
            for name, result in results.items()
            if result.get("detected") is True
        }

    # =====================================================
    # Pattern Count
    # =====================================================

    def pattern_count(self) -> int:
        """
        Return number of registered patterns.
        """

        return len(self._detectors)

    # =====================================================
    # Clear Registry
    # =====================================================

    def clear(self) -> None:
        """
        Remove all registered detectors.
        """

        self._detectors.clear()