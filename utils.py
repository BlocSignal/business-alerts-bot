# utils.py
from typing import List, Dict, Tuple
from config import settings

# Valid locations and categories
LOCATIONS = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut",
    "Delaware", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa",
    "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan",
    "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire",
    "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio",
    "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota",
    "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia",
    "Wisconsin", "Wyoming"
]

CATEGORIES = ["Restaurants", "Retail", "Manufacturing", "Services", "Healthcare"]


def normalize(s: str) -> str:
    """Normalize a string to title case."""
    return s.strip().title()


def is_valid_location(loc: str) -> bool:
    """Check if location is valid."""
    return normalize(loc) in LOCATIONS


def is_valid_category(cat: str) -> bool:
    """Check if category is valid."""
    return normalize(cat) in CATEGORIES


def validate_locations(locations_str: str) -> Tuple[bool, List[str], List[str]]:
    """
    Validate comma-separated locations.
    
    Returns:
        (all_valid, valid_locations, invalid_locations)
    """
    locations = [normalize(loc) for loc in locations_str.split(",")]
    valid = [loc for loc in locations if is_valid_location(loc)]
    invalid = [loc for loc in locations if not is_valid_location(loc)]
    
    return len(invalid) == 0, valid, invalid


def validate_categories(categories_str: str) -> Tuple[bool, List[str], List[str]]:
    """
    Validate comma-separated categories.
    
    Returns:
        (all_valid, valid_categories, invalid_categories)
    """
    categories = [normalize(cat) for cat in categories_str.split(",")]
    valid = [cat for cat in categories if is_valid_category(cat)]
    invalid = [cat for cat in categories if not is_valid_category(cat)]
    
    return len(invalid) == 0, valid, invalid


def validate_price_range(min_price: int, max_price: int) -> Tuple[bool, str]:
    """
    Validate price range.
    
    Returns:
        (is_valid, error_message)
    """
    if min_price < 0:
        return False, "Minimum price cannot be negative."
    
    if max_price < 0:
        return False, "Maximum price cannot be negative."
    
    if min_price > max_price:
        return False, "Minimum price cannot be greater than maximum price."
    
    if max_price > settings.max_price:
        return False, f"Maximum price cannot exceed ${settings.max_price:,}."
    
    return True, ""


def validate_roi(min_roi: float) -> Tuple[bool, str]:
    """
    Validate ROI value.
    
    Returns:
        (is_valid, error_message)
    """
    if min_roi < 0:
        return False, "Minimum ROI cannot be negative."
    
    if min_roi > 1000:
        return False, "Minimum ROI seems unrealistic (max 1000%)."
    
    return True, ""


def validate_cashflow(min_cashflow: float) -> Tuple[bool, str]:
    """
    Validate cashflow value.
    
    Returns:
        (is_valid, error_message)
    """
    if min_cashflow < 0:
        return False, "Minimum cash flow cannot be negative."
    
    return True, ""


def format_listing(listing: Dict) -> str:
    """Format a listing for display in Telegram."""
    revenue = listing.get('revenue', 0)
    established = listing.get('established', 'N/A')
    description = listing.get('description', '')
    
    # Truncate description
    if description and len(description) > 150:
        description = description[:150] + "..."
    
    text = (
        f"<b>{listing['title']}</b>\n"
        f"📍 {listing['location']}\n"
        f"💰 Price: <b>${listing['price']:,}</b>\n"
        f"💵 Cash Flow: <b>${listing.get('cash_flow', 0):,}/yr</b>\n"
        f"📈 ROI: <b>{listing.get('roi_score', 0):.1f}%</b>\n"
    )
    
    if revenue:
        text += f"📊 Revenue: <b>${revenue:,}/yr</b>\n"
    
    if established != 'N/A':
        text += f"🏢 Established: <b>{established}</b>\n"
    
    if description:
        text += f"\n{description}\n"
    
    text += f"\n🔗 <a href='{listing['url']}'>View Full Listing</a>"
    
    return text


def format_subscription(sub) -> str:
    """Format a subscription for display."""
    return (
        f"<b>Subscription #{sub.id}</b>\n"
        f"📍 Locations: {sub.locations}\n"
        f"🏪 Categories: {sub.categories}\n"
        f"💰 Price Range: ${sub.min_price:,} – ${sub.max_price:,}\n"
        f"📈 Min ROI: {sub.min_roi}%\n"
        f"💵 Min Cash Flow: ${sub.min_cashflow:,}/yr\n"
    )


def filter_listings_by_subscription(
    listings: List[Dict],
    subscription
) -> List[Dict]:
    """
    Filter listings based on subscription criteria.
    
    Returns:
        Filtered list of listings
    """
    matches = []
    
    for listing in listings:
        # Check price range
        if not (subscription.min_price <= listing['price'] <= subscription.max_price):
            continue
        
        # Check ROI
        if listing.get('roi_score', 0) < subscription.min_roi:
            continue
        
        # Check cash flow
        if listing.get('cash_flow', 0) < subscription.min_cashflow:
            continue
        
        matches.append(listing)
    
    return matches


def get_listing_id(listing: Dict) -> str:
    """Extract unique ID from listing."""
    return listing.get("id") or listing["url"]
