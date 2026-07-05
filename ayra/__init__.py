"""Ayra Radiology Core — Clinical Diagnostic Engine

Pure diagnostic logic without UI or HTTP wrapper.
Extracted from OGK CT Expert Navigator.
"""

__version__ = "0.1.0"
__title__ = "Ayra Radiology Core"
__description__ = "Independent clinical diagnostic engine for lung CT analysis"
__author__ = "Radiology Team"

from .core.ayra_core import diagnose, get_next_question

__all__ = [
    "diagnose",
    "get_next_question",
]
