# database.py
from typing import List, Optional
from datetime import datetime, timezone
from contextlib import contextmanager
from sqlmodel import create_engine, Session, select, or_, and_
from sqlalchemy.exc import IntegrityError
import logging

from models import Subscription, SentListing, CacheMetadata, SQLModel
from config import settings

logger = logging.getLogger(__name__)

# Create engine
engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
)


def init_db():
    """Initialize database tables."""
    SQLModel.metadata.create_all(engine)
    logger.info("Database initialized")


@contextmanager
def get_session():
    """Context manager for database sessions."""
    session = Session(engine)
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        session.close()


# --- Subscription Operations ---

def create_subscription(
    user_id: int,
    locations: str,
    categories: str,
    min_price: int,
    max_price: int,
    min_roi: float,
    min_cashflow: float
) -> tuple[bool, str]:
    """
    Create a new subscription.
    
    Returns:
        (success, message)
    """
    try:
        with get_session() as session:
            # Check subscription limit
            count = session.exec(
                select(Subscription)
                .where(Subscription.user_id == user_id)
                .where(Subscription.is_active == True)
            ).all()
            
            if len(count) >= settings.max_subscriptions_per_user:
                return False, f"Maximum {settings.max_subscriptions_per_user} subscriptions reached."
            
            sub = Subscription(
                user_id=user_id,
                locations=locations,
                categories=categories,
                min_price=min_price,
                max_price=max_price,
                min_roi=min_roi,
                min_cashflow=min_cashflow,
            )
            session.add(sub)
            session.commit()
            logger.info(f"Created subscription for user {user_id}")
            return True, "Subscription created successfully!"
            
    except IntegrityError:
        return False, "Duplicate subscription. This exact subscription already exists."
    except Exception as e:
        logger.error(f"Failed to create subscription: {e}")
        return False, f"Error creating subscription: {str(e)}"


def get_user_subscriptions(user_id: int) -> List[Subscription]:
    """Get all active subscriptions for a user."""
    with get_session() as session:
        return session.exec(
            select(Subscription)
            .where(Subscription.user_id == user_id)
            .where(Subscription.is_active == True)
        ).all()


def get_all_active_subscriptions() -> List[Subscription]:
    """Get all active subscriptions."""
    with get_session() as session:
        return session.exec(
            select(Subscription)
            .where(Subscription.is_active == True)
        ).all()


def delete_subscription(subscription_id: int, user_id: int) -> tuple[bool, str]:
    """
    Delete a subscription (soft delete by setting is_active=False).
    
    Returns:
        (success, message)
    """
    try:
        with get_session() as session:
            sub = session.exec(
                select(Subscription)
                .where(Subscription.id == subscription_id)
                .where(Subscription.user_id == user_id)
            ).first()
            
            if not sub:
                return False, "Subscription not found."
            
            sub.is_active = False
            session.add(sub)
            session.commit()
            logger.info(f"Deleted subscription {subscription_id} for user {user_id}")
            return True, "Subscription deleted successfully!"
            
    except Exception as e:
        logger.error(f"Failed to delete subscription: {e}")
        return False, f"Error deleting subscription: {str(e)}"


def delete_all_user_subscriptions(user_id: int) -> tuple[bool, str]:
    """Delete all subscriptions for a user."""
    try:
        with get_session() as session:
            subs = session.exec(
                select(Subscription)
                .where(Subscription.user_id == user_id)
                .where(Subscription.is_active == True)
            ).all()
            
            if not subs:
                return False, "No active subscriptions found."
            
            for sub in subs:
                sub.is_active = False
                session.add(sub)
            
            session.commit()
            logger.info(f"Deleted all subscriptions for user {user_id}")
            return True, f"Deleted {len(subs)} subscription(s)."
            
    except Exception as e:
        logger.error(f"Failed to delete subscriptions: {e}")
        return False, f"Error deleting subscriptions: {str(e)}"


# --- Sent Listing Operations ---

def is_listing_sent(listing_id: str, user_id: Optional[int] = None) -> bool:
    """
    Check if a listing has already been sent.
    
    If user_id is None, checks for global sends.
    If user_id is provided, checks for that specific user.
    """
    try:
        with get_session() as session:
            if user_id is None:
                # Check for global sends (user_id IS NULL)
                stmt = select(SentListing).where(
                    and_(
                        SentListing.listing_id == listing_id,
                        SentListing.user_id.is_(None)
                    )
                )
            else:
                # Check for specific user or global sends
                stmt = select(SentListing).where(
                    and_(
                        SentListing.listing_id == listing_id,
                        or_(
                            SentListing.user_id == user_id,
                            SentListing.user_id.is_(None)
                        )
                    )
                )
            
            result = session.exec(stmt).first()
            return result is not None
            
    except Exception as e:
        logger.error(f"Error checking sent listing: {e}")
        return False  # Fail open to avoid blocking sends


def mark_listing_sent(listing_id: str, user_id: Optional[int] = None) -> bool:
    """
    Mark a listing as sent.
    
    Returns:
        True if successfully marked, False otherwise
    """
    try:
        with get_session() as session:
            sent = SentListing(listing_id=listing_id, user_id=user_id)
            session.add(sent)
            session.commit()
            return True
            
    except IntegrityError:
        # Already exists, that's fine
        return True
    except Exception as e:
        logger.error(f"Failed to mark listing as sent: {e}")
        return False


def cleanup_old_sent_listings(days: int = 90):
    """Remove sent listing records older than specified days."""
    try:
        with get_session() as session:
            cutoff = datetime.now(timezone.utc).replace(
                tzinfo=None
            ) - timedelta(days=days)
            
            result = session.exec(
                select(SentListing).where(SentListing.sent_at < cutoff)
            ).all()
            
            for record in result:
                session.delete(record)
            
            session.commit()
            logger.info(f"Cleaned up {len(result)} old sent listing records")
            
    except Exception as e:
        logger.error(f"Failed to cleanup old sent listings: {e}")


# --- Cache Metadata Operations ---

def update_cache_metadata(
    key: str,
    listing_count: int,
    error: Optional[str] = None
):
    """Update cache metadata for a key."""
    try:
        with get_session() as session:
            metadata = session.exec(
                select(CacheMetadata).where(CacheMetadata.key == key)
            ).first()
            
            if metadata:
                metadata.last_refresh = datetime.now(timezone.utc)
                metadata.listing_count = listing_count
                if error:
                    metadata.error_count += 1
                    metadata.last_error = error
                else:
                    metadata.error_count = 0
                    metadata.last_error = None
            else:
                metadata = CacheMetadata(
                    key=key,
                    listing_count=listing_count,
                    error_count=1 if error else 0,
                    last_error=error
                )
            
            session.add(metadata)
            session.commit()
            
    except Exception as e:
        logger.error(f"Failed to update cache metadata: {e}")


def get_cache_stats() -> List[CacheMetadata]:
    """Get all cache metadata."""
    with get_session() as session:
        return session.exec(select(CacheMetadata)).all()
