# cache_manager.py
import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass

from config import settings
from database import update_cache_metadata

logger = logging.getLogger(__name__)

try:
    from fetch_apify import fetch_listings
except ImportError:
    logger.error("fetch_apify.py not found!")
    def fetch_listings(*args, **kwargs): 
        return []


@dataclass
class CacheEntry:
    """Single cache entry with metadata."""
    listings: List[Dict]
    timestamp: datetime
    error: Optional[str] = None


class ListingsCache:
    """Manages in-memory cache of business listings."""
    
    def __init__(self):
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = asyncio.Lock()
        self._last_full_refresh: Optional[datetime] = None
        
    def _make_key(self, location: str, category: str) -> str:
        """Create cache key from location and category."""
        return f"{location}_{category}"
    
    def get(self, location: str, category: str) -> List[Dict]:
        """Get listings from cache."""
        key = self._make_key(location, category)
        entry = self._cache.get(key)
        
        if not entry:
            return []
        
        # Check if cache is stale
        age = datetime.now(timezone.utc) - entry.timestamp
        if age > timedelta(seconds=settings.cache_ttl_seconds):
            logger.warning(f"Cache for {key} is stale ({age.total_seconds()}s old)")
        
        return entry.listings
    
    def get_all(self) -> Dict[str, List[Dict]]:
        """Get all cached listings."""
        return {key: entry.listings for key, entry in self._cache.items()}
    
    async def set(
        self, 
        location: str, 
        category: str, 
        listings: List[Dict],
        error: Optional[str] = None
    ):
        """Set listings in cache."""
        key = self._make_key(location, category)
        
        async with self._lock:
            # Keep only top listings by ROI
            sorted_listings = sorted(
                listings, 
                key=lambda x: x.get('roi_score', 0), 
                reverse=True
            )[:settings.cache_max_listings_per_key]
            
            self._cache[key] = CacheEntry(
                listings=sorted_listings,
                timestamp=datetime.now(timezone.utc),
                error=error
            )
            
            # Update database metadata
            update_cache_metadata(key, len(sorted_listings), error)
    
    def clear(self):
        """Clear all cache."""
        self._cache.clear()
        logger.info("Cache cleared")
    
    def get_stats(self) -> Dict:
        """Get cache statistics."""
        total_listings = sum(len(entry.listings) for entry in self._cache.items())
        errors = sum(1 for entry in self._cache.values() if entry.error)
        
        return {
            "total_keys": len(self._cache),
            "total_listings": total_listings,
            "errors": errors,
            "last_refresh": self._last_full_refresh,
        }
    
    async def refresh(self, locations: List[str], categories: List[str]) -> Dict:
        """
        Refresh cache for given locations and categories.
        Uses parallel fetching for better performance.
        
        Returns:
            Statistics about the refresh operation
        """
        logger.info(f"Refreshing cache for {len(locations)} locations, {len(categories)} categories")
        start_time = datetime.now(timezone.utc)
        
        # Create tasks for parallel fetching
        tasks = []
        for location in locations:
            for category in categories:
                task = self._fetch_and_cache(location, category)
                tasks.append(task)
        
        # Execute in batches to avoid overwhelming the API
        batch_size = 10
        results = []
        
        for i in range(0, len(tasks), batch_size):
            batch = tasks[i:i + batch_size]
            batch_results = await asyncio.gather(*batch, return_exceptions=True)
            results.extend(batch_results)
            
            # Delay between batches
            if i + batch_size < len(tasks):
                await asyncio.sleep(2)
        
        # Count successes and failures
        successes = sum(1 for r in results if r is True)
        failures = sum(1 for r in results if isinstance(r, Exception) or r is False)
        
        self._last_full_refresh = datetime.now(timezone.utc)
        elapsed = (self._last_full_refresh - start_time).total_seconds()
        
        stats = {
            "success_count": successes,
            "failure_count": failures,
            "total_count": len(results),
            "elapsed_seconds": elapsed,
            "timestamp": self._last_full_refresh,
        }
        
        logger.info(
            f"Cache refresh complete: {successes}/{len(results)} successful "
            f"in {elapsed:.1f}s"
        )
        
        return stats
    
    async def _fetch_and_cache(self, location: str, category: str) -> bool:
        """
        Fetch listings for a location/category and cache them.
        
        Returns:
            True on success, False on failure
        """
        key = self._make_key(location, category)
        
        try:
            # Fetch listings (run in thread pool since it's blocking)
            loop = asyncio.get_event_loop()
            listings = await loop.run_in_executor(
                None,
                fetch_listings,
                location,
                category
            )
            
            await self.set(location, category, listings)
            logger.debug(f"{key}: Cached {len(listings)} listings")
            
            # Small delay to be nice to the API
            await asyncio.sleep(settings.fetch_delay_seconds)
            
            return True
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Failed to fetch {key}: {error_msg}")
            await self.set(location, category, [], error=error_msg)
            return False
    
    def needs_refresh(self) -> bool:
        """Check if cache needs refreshing."""
        if not self._last_full_refresh:
            return True
        
        age = datetime.now(timezone.utc) - self._last_full_refresh
        return age > timedelta(seconds=settings.cache_ttl_seconds)


# Singleton instance
cache = ListingsCache()
