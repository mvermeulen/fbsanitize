"""Facebook Content Sanitizer - Analyze and sanitize Facebook data using Ollama AI."""

__version__ = "0.1.0"
__author__ = "Your Name"

from fbsanitize.models import (
    FacebookPost,
    FacebookMessage,
    SanitizationSuggestion,
    AnalysisReport,
)

__all__ = [
    "FacebookPost",
    "FacebookMessage",
    "SanitizationSuggestion",
    "AnalysisReport",
]
