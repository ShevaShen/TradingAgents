"""Main performance tracking class."""

import os
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple
import yfinance as yf

from .models import PerformanceRecord, FuturePrice
from .metrics import calculate_metrics_summary, is_prediction_correct


class PerformanceTracker:
    """Tracks predictions and compares them against actual stock prices."""

    def __init__(self, tracking_dir: str = "./performance_tracking"):
        """
        Initialize the PerformanceTracker.

        Args:
            tracking_dir: Directory to store tracking data
        """
        self.tracking_dir = Path(tracking_dir)
        self.records_dir = self.tracking_dir / "records"
        self.index_file = self.tracking_dir / "index.json"

        # Create directories if they don't exist
        self.tracking_dir.mkdir(parents=True, exist_ok=True)
        self.records_dir.mkdir(parents=True, exist_ok=True)

        # Initialize index if it doesn't exist
        if not self.index_file.exists():
            self._save_index([])

    def _load_index(self) -> List[Dict]:
        """Load the index file containing all record references."""
        if not self.index_file.exists():
            return []
        with open(self.index_file, "r") as f:
            return json.load(f)

    def _save_index(self, index: List[Dict]):
        """Save the index file."""
        with open(self.index_file, "w") as f:
            json.dump(index, f, indent=2)

    def _get_record_path(self, ticker: str, analysis_date: str) -> Path:
        """Get the file path for a specific record."""
        ticker_dir = self.records_dir / ticker.upper()
        ticker_dir.mkdir(parents=True, exist_ok=True)
        return ticker_dir / f"{analysis_date}.json"

    def _record_exists(self, ticker: str, analysis_date: str) -> bool:
        """Check if a record already exists for the given ticker and date."""
        return self._get_record_path(ticker, analysis_date).exists()

    def record_prediction(
        self,
        ticker: str,
        analysis_date: str,
        recommendation: str,
        price: float
    ) -> Optional[PerformanceRecord]:
        """
        Save a new prediction record.

        Args:
            ticker: Stock ticker symbol
            analysis_date: Date of analysis (YYYY-MM-DD)
            recommendation: BUY, SELL, or HOLD
            price: Stock price at time of analysis

        Returns:
            The created PerformanceRecord or None if record already exists
        """
        ticker = ticker.upper()
        recommendation = recommendation.upper()

        # Check for duplicate
        if self._record_exists(ticker, analysis_date):
            return None

        # Create record
        record = PerformanceRecord(
            ticker=ticker,
            analysis_date=analysis_date,
            recommendation=recommendation,
            price_at_analysis=price
        )

        # Calculate target dates for future prices
        analysis_dt = datetime.strptime(analysis_date, "%Y-%m-%d")
        horizons = {
            "1d": (analysis_dt + timedelta(days=1)).strftime("%Y-%m-%d"),
            "5d": (analysis_dt + timedelta(days=5)).strftime("%Y-%m-%d"),
            "30d": (analysis_dt + timedelta(days=30)).strftime("%Y-%m-%d")
        }

        # Initialize future_prices with target dates
        record.future_prices = {
            horizon: FuturePrice(date=target_date)
            for horizon, target_date in horizons.items()
        }

        # Save record
        record_path = self._get_record_path(ticker, analysis_date)
        with open(record_path, "w") as f:
            json.dump(record.to_dict(), f, indent=2)

        # Update index
        index = self._load_index()
        index.append({
            "record_id": record.record_id,
            "ticker": ticker,
            "analysis_date": analysis_date,
            "file_path": str(record_path.relative_to(self.tracking_dir))
        })
        self._save_index(index)

        return record

    def get_record(self, ticker: str, analysis_date: str) -> Optional[PerformanceRecord]:
        """
        Get a single record by ticker and date.

        Args:
            ticker: Stock ticker symbol
            analysis_date: Date of analysis (YYYY-MM-DD)

        Returns:
            PerformanceRecord or None if not found
        """
        record_path = self._get_record_path(ticker.upper(), analysis_date)
        if not record_path.exists():
            return None

        with open(record_path, "r") as f:
            data = json.load(f)
        return PerformanceRecord.from_dict(data)

    def get_all_records(self, ticker: Optional[str] = None) -> List[PerformanceRecord]:
        """
        Get all records, optionally filtered by ticker.

        Args:
            ticker: Optional ticker to filter by

        Returns:
            List of PerformanceRecord objects
        """
        records = []
        index = self._load_index()

        for entry in index:
            if ticker and entry["ticker"].upper() != ticker.upper():
                continue

            record_path = self.tracking_dir / entry["file_path"]
            if record_path.exists():
                with open(record_path, "r") as f:
                    data = json.load(f)
                records.append(PerformanceRecord.from_dict(data))

        # Sort by analysis_date descending
        records.sort(key=lambda r: r.analysis_date, reverse=True)
        return records

    def _get_price_for_date(self, ticker: str, target_date: str) -> Optional[float]:
        """
        Fetch the closing price for a ticker on a specific date.
        Handles weekends/holidays by using the next available trading day.
        Falls back to the most recent available price if exact date fails.

        Args:
            ticker: Stock ticker symbol
            target_date: Target date (YYYY-MM-DD)

        Returns:
            Closing price or None if not available
        """
        target_dt = datetime.strptime(target_date, "%Y-%m-%d")
        today = datetime.now()

        # Don't fetch future prices
        if target_dt.date() > today.date():
            return None

        try:
            ticker_obj = yf.Ticker(ticker)

            # Try fetching a forward range first (handles weekends/holidays)
            start_date = target_dt.strftime("%Y-%m-%d")
            end_date = (target_dt + timedelta(days=7)).strftime("%Y-%m-%d")
            data = ticker_obj.history(start=start_date, end=end_date)

            if data is not None and not data.empty and "Close" in data.columns:
                close_val = data["Close"].iloc[0]
                if close_val is not None:
                    return round(float(close_val), 2)

            # Fallback: fetch a backward range to find the most recent price
            start_fallback = (target_dt - timedelta(days=7)).strftime("%Y-%m-%d")
            end_fallback = (target_dt + timedelta(days=1)).strftime("%Y-%m-%d")
            data = ticker_obj.history(start=start_fallback, end=end_fallback)

            if data is not None and not data.empty and "Close" in data.columns:
                close_val = data["Close"].iloc[-1]  # last available price
                if close_val is not None:
                    return round(float(close_val), 2)

            # Last resort: use recent period
            data = ticker_obj.history(period="5d")
            if data is not None and not data.empty and "Close" in data.columns:
                close_val = data["Close"].iloc[-1]
                if close_val is not None:
                    return round(float(close_val), 2)
        except Exception:
            pass

        return None

    def update_prices(
        self,
        ticker: Optional[str] = None,
        horizons: Optional[List[int]] = None
    ) -> Dict[str, int]:
        """
        Fetch actual prices for past predictions that are missing prices.

        Args:
            ticker: Optional ticker to filter by
            horizons: List of horizons in days (default [1, 5, 30])

        Returns:
            Dictionary with update statistics
        """
        if horizons is None:
            horizons = [1, 5, 30]

        horizon_keys = [f"{h}d" for h in horizons]
        records = self.get_all_records(ticker)

        stats = {
            "records_checked": len(records),
            "prices_updated": 0,
            "records_updated": 0,
            "updates_by_record": []
        }

        for record in records:
            record_updated = False
            record_stats = {
                "ticker": record.ticker,
                "analysis_date": record.analysis_date,
                "horizons": {}
            }

            for horizon_key in horizon_keys:
                future_price = record.future_prices.get(horizon_key)

                if future_price is None:
                    record_stats["horizons"][horizon_key] = "missing"
                    continue

                # Skip if price already fetched
                if future_price.price is not None:
                    record_stats["horizons"][horizon_key] = "already_set"
                    continue

                # Try to fetch the price
                price = self._get_price_for_date(record.ticker, future_price.date)

                if price is not None:
                    # Calculate change percentage
                    change_pct = round(
                        ((price - record.price_at_analysis) / record.price_at_analysis) * 100,
                        2
                    )

                    # Update the future price
                    future_price.price = price
                    future_price.change_pct = change_pct
                    record_updated = True
                    stats["prices_updated"] += 1
                    record_stats["horizons"][horizon_key] = "updated"
                else:
                    record_stats["horizons"][horizon_key] = "pending"

            if record_updated:
                # Save the updated record
                record.update_timestamp()
                record_path = self._get_record_path(record.ticker, record.analysis_date)
                with open(record_path, "w") as f:
                    json.dump(record.to_dict(), f, indent=2)
                stats["records_updated"] += 1

            stats["updates_by_record"].append(record_stats)

        return stats

    def calculate_metrics(self, ticker: Optional[str] = None) -> Dict:
        """
        Calculate accuracy statistics for predictions.

        Args:
            ticker: Optional ticker to filter by

        Returns:
            Dictionary containing metrics
        """
        records = self.get_all_records(ticker)
        return calculate_metrics_summary(records)

    def get_prediction_history(
        self,
        ticker: str,
        limit: int = 10
    ) -> List[Dict]:
        """
        Get prediction history for a ticker formatted for display.

        Args:
            ticker: Stock ticker symbol
            limit: Maximum number of records to return

        Returns:
            List of formatted prediction records
        """
        records = self.get_all_records(ticker)[:limit]
        history = []

        for record in records:
            entry = {
                "date": record.analysis_date,
                "recommendation": record.recommendation,
                "price": record.price_at_analysis,
                "horizons": {}
            }

            for horizon_key, future_price in record.future_prices.items():
                if future_price is None:
                    entry["horizons"][horizon_key] = {"status": "missing"}
                elif future_price.price is None:
                    entry["horizons"][horizon_key] = {"status": "pending"}
                else:
                    correct = is_prediction_correct(
                        record.recommendation,
                        future_price.change_pct
                    )
                    entry["horizons"][horizon_key] = {
                        "status": "complete",
                        "change_pct": future_price.change_pct,
                        "correct": correct
                    }

            history.append(entry)

        return history
