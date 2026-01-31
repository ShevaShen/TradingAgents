"""Metrics calculation for performance tracking."""

from typing import List, Dict, Optional
from .models import PerformanceRecord


def is_prediction_correct(recommendation: str, change_pct: float) -> bool:
    """
    Determine if a prediction was correct based on the recommendation and price change.

    Args:
        recommendation: BUY, SELL, or HOLD
        change_pct: The percentage change in price

    Returns:
        True if prediction was correct, False otherwise

    Rules:
        - BUY is correct if price went up (change_pct > 0)
        - SELL is correct if price went down (change_pct < 0)
        - HOLD is correct if price moved less than 2% in either direction
    """
    recommendation = recommendation.upper()

    if recommendation == "BUY":
        return change_pct > 0
    elif recommendation == "SELL":
        return change_pct < 0
    elif recommendation == "HOLD":
        return abs(change_pct) < 2.0
    else:
        return False


def calculate_accuracy(records: List[PerformanceRecord], horizon: str) -> Optional[float]:
    """
    Calculate the accuracy percentage for predictions at a specific time horizon.

    Args:
        records: List of PerformanceRecord objects
        horizon: Time horizon key (e.g., "1d", "5d", "30d")

    Returns:
        Accuracy percentage (0-100) or None if no valid records
    """
    valid_records = []
    correct_count = 0

    for record in records:
        future_price = record.future_prices.get(horizon)
        if future_price is not None and future_price.change_pct is not None:
            valid_records.append(record)
            if is_prediction_correct(record.recommendation, future_price.change_pct):
                correct_count += 1

    if not valid_records:
        return None

    return (correct_count / len(valid_records)) * 100


def calculate_returns(records: List[PerformanceRecord], recommendation_type: str, horizon: str = "5d") -> Optional[float]:
    """
    Calculate the average return for a specific recommendation type.

    Args:
        records: List of PerformanceRecord objects
        recommendation_type: BUY, SELL, or HOLD
        horizon: Time horizon to use for returns (default "5d")

    Returns:
        Average return percentage or None if no valid records
    """
    recommendation_type = recommendation_type.upper()
    returns = []

    for record in records:
        if record.recommendation.upper() != recommendation_type:
            continue

        future_price = record.future_prices.get(horizon)
        if future_price is not None and future_price.change_pct is not None:
            # For SELL recommendations, we want the inverse return
            if recommendation_type == "SELL":
                returns.append(-future_price.change_pct)
            else:
                returns.append(future_price.change_pct)

    if not returns:
        return None

    return sum(returns) / len(returns)


def calculate_accuracy_by_recommendation(records: List[PerformanceRecord], recommendation_type: str, horizon: str = "5d") -> Optional[float]:
    """
    Calculate accuracy for a specific recommendation type at a given horizon.

    Args:
        records: List of PerformanceRecord objects
        recommendation_type: BUY, SELL, or HOLD
        horizon: Time horizon key

    Returns:
        Accuracy percentage (0-100) or None if no valid records
    """
    recommendation_type = recommendation_type.upper()
    filtered_records = [r for r in records if r.recommendation.upper() == recommendation_type]
    return calculate_accuracy(filtered_records, horizon)


def calculate_metrics_summary(records: List[PerformanceRecord]) -> Dict:
    """
    Calculate a comprehensive metrics summary for all records.

    Args:
        records: List of PerformanceRecord objects

    Returns:
        Dictionary containing all metrics
    """
    horizons = ["1d", "5d", "30d"]
    recommendation_types = ["BUY", "SELL", "HOLD"]

    # Count records by recommendation
    recommendation_counts = {rec: 0 for rec in recommendation_types}
    for record in records:
        rec = record.recommendation.upper()
        if rec in recommendation_counts:
            recommendation_counts[rec] += 1

    # Calculate accuracy by horizon
    accuracy_by_horizon = {}
    for horizon in horizons:
        acc = calculate_accuracy(records, horizon)
        accuracy_by_horizon[horizon] = acc

    # Calculate overall accuracy (using 5d as the default)
    overall_accuracy = calculate_accuracy(records, "5d")

    # Calculate metrics by recommendation type
    by_recommendation = {}
    for rec_type in recommendation_types:
        rec_records = [r for r in records if r.recommendation.upper() == rec_type]
        by_recommendation[rec_type] = {
            "count": len(rec_records),
            "accuracy": calculate_accuracy(rec_records, "5d"),
            "avg_return": calculate_returns(records, rec_type, "5d")
        }

    return {
        "total_predictions": len(records),
        "overall_accuracy": overall_accuracy,
        "recommendation_counts": recommendation_counts,
        "accuracy_by_horizon": accuracy_by_horizon,
        "by_recommendation": by_recommendation
    }
