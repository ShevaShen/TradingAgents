"""Data models for performance tracking."""

from dataclasses import dataclass, field
from typing import Optional, Dict
from datetime import datetime
import uuid


@dataclass
class FuturePrice:
    """Represents a future price point for a specific time horizon."""
    date: str  # YYYY-MM-DD format
    price: Optional[float] = None
    change_pct: Optional[float] = None

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "date": self.date,
            "price": self.price,
            "change_pct": self.change_pct
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "FuturePrice":
        """Create FuturePrice from dictionary."""
        if data is None:
            return None
        return cls(
            date=data.get("date"),
            price=data.get("price"),
            change_pct=data.get("change_pct")
        )


@dataclass
class PerformanceRecord:
    """A single prediction record with tracked future prices."""
    ticker: str
    analysis_date: str  # YYYY-MM-DD format
    recommendation: str  # BUY, SELL, or HOLD
    price_at_analysis: float
    record_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    future_prices: Dict[str, Optional[FuturePrice]] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")

    def __post_init__(self):
        """Initialize default future_prices if not provided."""
        if not self.future_prices:
            self.future_prices = {
                "1d": None,
                "5d": None,
                "30d": None
            }

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        future_prices_dict = {}
        for horizon, fp in self.future_prices.items():
            if fp is None:
                future_prices_dict[horizon] = None
            elif isinstance(fp, FuturePrice):
                future_prices_dict[horizon] = fp.to_dict()
            else:
                future_prices_dict[horizon] = fp

        return {
            "record_id": self.record_id,
            "ticker": self.ticker,
            "analysis_date": self.analysis_date,
            "recommendation": self.recommendation,
            "price_at_analysis": self.price_at_analysis,
            "future_prices": future_prices_dict,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "PerformanceRecord":
        """Create PerformanceRecord from dictionary."""
        future_prices = {}
        for horizon, fp_data in data.get("future_prices", {}).items():
            if fp_data is None:
                future_prices[horizon] = None
            else:
                future_prices[horizon] = FuturePrice.from_dict(fp_data)

        return cls(
            record_id=data.get("record_id", str(uuid.uuid4())),
            ticker=data["ticker"],
            analysis_date=data["analysis_date"],
            recommendation=data["recommendation"],
            price_at_analysis=data["price_at_analysis"],
            future_prices=future_prices,
            created_at=data.get("created_at", datetime.utcnow().isoformat() + "Z"),
            updated_at=data.get("updated_at", datetime.utcnow().isoformat() + "Z")
        )

    def update_timestamp(self):
        """Update the updated_at timestamp."""
        self.updated_at = datetime.utcnow().isoformat() + "Z"
