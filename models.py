# models.py
from typing import Optional
from datetime import datetime, timezone
from sqlmodel import SQLModel, Field, UniqueConstraint, Index


class Subscription(SQLModel, table=True):
    """User subscription for business listing alerts."""
    
    __tablename__ = "subscriptions"
    __table_args__ = (
        # Prevent duplicate subscriptions with same criteria
        UniqueConstraint(
            "user_id", "locations", "categories", 
            "min_price", "max_price", "min_roi", "min_cashflow",
            name="unique_subscription"
        ),
        Index("idx_user_id", "user_id"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    
    # Comma-separated values
    locations: str = Field(max_length=1000)
    categories: str = Field(max_length=500)
    
    # Filter criteria
    min_price: int = Field(ge=0)
    max_price: int = Field(ge=0)
    min_roi: float = Field(ge=0)
    min_cashflow: float = Field(ge=0)
    
    # Metadata
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    is_active: bool = Field(default=True)
    
    def __repr__(self) -> str:
        return (
            f"Subscription(id={self.id}, user={self.user_id}, "
            f"locs={self.locations}, cats={self.categories})"
        )


class SentListing(SQLModel, table=True):
    """Track which listings have been sent to prevent duplicates."""
    
    __tablename__ = "sent_listings"
    __table_args__ = (
        # Unique constraint: one listing can only be sent once per user
        UniqueConstraint("listing_id", "user_id", name="unique_sent_listing"),
        Index("idx_listing_id", "listing_id"),
        Index("idx_user_id", "user_id"),
        Index("idx_sent_at", "sent_at"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    listing_id: str = Field(max_length=500)
    user_id: Optional[int] = Field(default=None)  # None = sent globally
    sent_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    
    def __repr__(self) -> str:
        return f"SentListing(listing={self.listing_id}, user={self.user_id})"


class CacheMetadata(SQLModel, table=True):
    """Track cache refresh status and metrics."""
    
    __tablename__ = "cache_metadata"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    key: str = Field(unique=True, max_length=200)  # e.g., "Florida_Restaurants"
    last_refresh: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    listing_count: int = Field(default=0)
    error_count: int = Field(default=0)
    last_error: Optional[str] = Field(default=None, max_length=1000)
    
    def __repr__(self) -> str:
        return f"CacheMetadata(key={self.key}, count={self.listing_count})"
