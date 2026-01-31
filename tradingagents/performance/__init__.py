"""Performance tracking module for TradingAgents."""

from .tracker import PerformanceTracker
from .models import PerformanceRecord, FuturePrice
from .metrics import (
    calculate_accuracy,
    calculate_returns,
    calculate_accuracy_by_recommendation,
    calculate_metrics_summary,
    is_prediction_correct
)

__all__ = [
    "PerformanceTracker",
    "PerformanceRecord",
    "FuturePrice",
    "calculate_accuracy",
    "calculate_returns",
    "calculate_accuracy_by_recommendation",
    "calculate_metrics_summary",
    "is_prediction_correct"
]
