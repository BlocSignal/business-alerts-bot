# test_bot.py
"""
Basic tests to validate bot functionality.
Run with: python test_bot.py
"""

import sys
import asyncio
from datetime import datetime, timezone

def test_imports():
    """Test that all modules import correctly."""
    print("Testing imports...")
    try:
        from config import settings
        from models import Subscription, SentListing, CacheMetadata
        from database import init_db, create_subscription, get_user_subscriptions
        from cache_manager import cache
        from utils import (
            normalize, validate_locations, validate_categories,
            validate_price_range, format_listing
        )
        from fetch_apify import fetch_listings
        print("✅ All imports successful")
        return True
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False


def test_database():
    """Test database initialization and operations."""
    print("\nTesting database...")
    try:
        from database import init_db, create_subscription, get_user_subscriptions
        
        # Initialize database
        init_db()
        print("✅ Database initialized")
        
        # Test creating subscription
        success, message = create_subscription(
            user_id=12345,
            locations="Florida,Texas",
            categories="Restaurants,Retail",
            min_price=100000,
            max_price=1000000,
            min_roi=15.0,
            min_cashflow=50000.0
        )
        
        if success:
            print(f"✅ Subscription created: {message}")
        else:
            print(f"⚠️  Subscription: {message}")
        
        # Test retrieving subscriptions
        subs = get_user_subscriptions(12345)
        print(f"✅ Retrieved {len(subs)} subscription(s)")
        
        # Test duplicate prevention
        success, message = create_subscription(
            user_id=12345,
            locations="Florida,Texas",
            categories="Restaurants,Retail",
            min_price=100000,
            max_price=1000000,
            min_roi=15.0,
            min_cashflow=50000.0
        )
        
        if not success and "Duplicate" in message:
            print("✅ Duplicate detection working")
        else:
            print(f"⚠️  Unexpected result: {message}")
        
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_validation():
    """Test validation functions."""
    print("\nTesting validation...")
    try:
        from utils import (
            validate_locations, validate_categories,
            validate_price_range, validate_roi, validate_cashflow
        )
        
        # Test location validation
        valid, good, bad = validate_locations("Florida,Texas,InvalidState")
        assert not valid
        assert len(good) == 2
        assert len(bad) == 1
        print("✅ Location validation works")
        
        # Test category validation
        valid, good, bad = validate_categories("Restaurants,InvalidCategory")
        assert not valid
        assert len(good) == 1
        assert len(bad) == 1
        print("✅ Category validation works")
        
        # Test price validation
        valid, error = validate_price_range(100000, 50000)
        assert not valid
        print("✅ Price range validation works")
        
        # Test ROI validation
        valid, error = validate_roi(-5)
        assert not valid
        print("✅ ROI validation works")
        
        # Test cashflow validation
        valid, error = validate_cashflow(-1000)
        assert not valid
        print("✅ Cashflow validation works")
        
        return True
        
    except Exception as e:
        print(f"❌ Validation test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_fetch_listings():
    """Test listing fetching."""
    print("\nTesting listing fetch...")
    try:
        from fetch_apify import fetch_listings
        
        # Fetch mock listings
        listings = fetch_listings("Florida", "Restaurants", max_results=5)
        
        if listings:
            print(f"✅ Fetched {len(listings)} listings")
            
            # Validate listing structure
            first = listings[0]
            required_fields = ['id', 'title', 'location', 'price', 'url']
            
            for field in required_fields:
                if field not in first:
                    print(f"❌ Missing field: {field}")
                    return False
            
            print("✅ Listing structure valid")
            print(f"   Sample: {first['title']} - ${first['price']:,}")
            return True
        else:
            print("⚠️  No listings returned (this is ok if using mock data)")
            return True
            
    except Exception as e:
        print(f"❌ Fetch test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_cache():
    """Test cache operations."""
    print("\nTesting cache...")
    try:
        from cache_manager import cache
        
        # Test cache set and get
        mock_listings = [
            {
                'id': 'test-1',
                'title': 'Test Business',
                'location': 'Florida',
                'price': 500000,
                'cash_flow': 100000,
                'roi_score': 20.0,
                'url': 'https://example.com/test-1'
            }
        ]
        
        await cache.set("Florida", "Restaurants", mock_listings)
        print("✅ Cache set operation successful")
        
        # Retrieve
        cached = cache.get("Florida", "Restaurants")
        if cached and len(cached) == 1:
            print("✅ Cache get operation successful")
        else:
            print(f"❌ Cache retrieval failed: got {len(cached) if cached else 0} items")
            return False
        
        # Test stats
        stats = cache.get_stats()
        print(f"✅ Cache stats: {stats['total_keys']} keys, {stats['total_listings']} listings")
        
        return True
        
    except Exception as e:
        print(f"❌ Cache test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_utils():
    """Test utility functions."""
    print("\nTesting utilities...")
    try:
        from utils import normalize, format_listing, get_listing_id
        
        # Test normalize
        assert normalize("  florida  ") == "Florida"
        print("✅ Normalize function works")
        
        # Test format_listing
        listing = {
            'title': 'Test Business',
            'location': 'Florida, USA',
            'price': 500000,
            'cash_flow': 100000,
            'roi_score': 20.0,
            'url': 'https://example.com/test',
            'revenue': 250000,
            'established': 2015,
        }
        
        formatted = format_listing(listing)
        assert 'Test Business' in formatted
        assert '500,000' in formatted
        print("✅ Format listing works")
        
        # Test get_listing_id
        listing_id = get_listing_id(listing)
        assert listing_id == 'https://example.com/test'
        print("✅ Get listing ID works")
        
        return True
        
    except Exception as e:
        print(f"❌ Utils test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_configuration():
    """Test configuration loading."""
    print("\nTesting configuration...")
    try:
        from config import settings
        
        # Check required settings exist
        assert hasattr(settings, 'telegram_token')
        assert hasattr(settings, 'cache_ttl_seconds')
        assert hasattr(settings, 'max_subscriptions_per_user')
        
        print(f"✅ Configuration loaded")
        print(f"   Cache TTL: {settings.cache_ttl_seconds}s")
        print(f"   Max subscriptions: {settings.max_subscriptions_per_user}")
        print(f"   Database: {settings.database_url}")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("BUSINESS ALERTS BOT - TEST SUITE")
    print("=" * 60)
    
    tests = [
        ("Imports", test_imports),
        ("Configuration", test_configuration),
        ("Database", test_database),
        ("Validation", test_validation),
        ("Utilities", test_utils),
        ("Fetch Listings", test_fetch_listings),
    ]
    
    results = []
    
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ {name} test crashed: {e}")
            results.append((name, False))
    
    # Run async tests
    print("\nRunning async tests...")
    try:
        result = asyncio.run(test_cache())
        results.append(("Cache", result))
    except Exception as e:
        print(f"❌ Cache test crashed: {e}")
        results.append(("Cache", False))
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {name}")
    
    print(f"\n{passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Bot is ready to use.")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please review errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
