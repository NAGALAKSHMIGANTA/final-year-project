"""Modular language and framework detectors (N3)."""

from .frameworks import detect_frameworks_and_package_managers
from .languages import detect_languages

__all__ = ["detect_languages", "detect_frameworks_and_package_managers"]
