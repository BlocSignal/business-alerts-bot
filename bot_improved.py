# bot_improved.py
import os
import logging
import asyncio
from datetime import datetime, time, timezone
from typing import List, Dict

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, Bot
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)
from telegram.constants import ParseMode
from telegram.error import TelegramError

from config import settings
from database import (
    init_db,
    create_subscription,
    get_user_subscriptions,
    get_all_active_subscriptions,
    delete_subscription,
    delete_all_user_subscriptions,
    is_listing_sent,
    mark_listing_sent,
)
from cache_manager import cache
from utils import (
    LOCATIONS,
    CATEGORIES,
    normalize,
    validate_locations,
    validate_categories,
    validate_price_range,
    validate_roi,
    validate_cashflow,
    format_listing,
    format_subscription,
    filter_listings_by_subscription,
    get_listing_id,
)

# --- Logging ---
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=getattr(logging, settings.log_level.upper()),
)
logger = logging.getLogger(__name__)

# --- Conversation States ---
LOCATION, CATEGORY, MIN_PRICE, MAX_PRICE, MIN_ROI, MIN_CASHFLOW = range(6)


# --- Command Handlers ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    keyboard = [
        [InlineKeyboardButton(cat, callback_data=f"cat_{cat}")]
        for cat in CATEGORIES
    ]
    keyboard.append([InlineKeyboardButton("📊 All Recent", callback_data="all_recent")])
    keyboard.append([InlineKeyboardButton("📝 My Subscriptions", callback_data="my_subs")])
    
    welcome_text = (
        "🏪 <b>Welcome to Business For Sale Alerts!</b>\n\n"
        "I help you find profitable business opportunities.\n\n"
        "<b>Quick Browse:</b>\n"
        "• Tap a category below to see latest listings\n\n"
        "<b>Commands:</b>\n"
        "• /subscribe - Set up custom alerts (guided)\n"
        "• /subscribe_quick - Quick subscribe with command\n"
        "• /mysubscriptions - View your subscriptions\n"
        "• /unsubscribe - Remove subscriptions\n"
        "• /help - Show all commands\n"
    )
    
    await update.message.reply_text(
        welcome_text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML,
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    help_text = (
        "<b>📚 Available Commands</b>\n\n"
        "<b>Browsing:</b>\n"
        "• /start - Main menu with category browsers\n\n"
        "<b>Subscriptions:</b>\n"
        "• /subscribe - Guided subscription setup\n"
        "• /subscribe_quick - Quick command-based subscribe\n"
        "  Format: /subscribe_quick Florida,Texas Restaurants 100000 500000 15 50000\n"
        "• /mysubscriptions - View all your subscriptions\n"
        "• /unsubscribe - Remove one or all subscriptions\n\n"
        "<b>Info:</b>\n"
        "• /stats - Show bot statistics\n"
        "• /help - Show this help message\n\n"
        "<b>Weekly Alerts:</b>\n"
        "You'll receive notifications every Monday with new matches!"
    )
    
    await update.message.reply_text(help_text, parse_mode=ParseMode.HTML)


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /stats command."""
    cache_stats = cache.get_stats()
    user_subs = get_user_subscriptions(update.effective_user.id)
    
    stats_text = (
        "<b>📊 Bot Statistics</b>\n\n"
        f"<b>Cache:</b>\n"
        f"• Total Locations/Categories: {cache_stats['total_keys']}\n"
        f"• Total Listings: {cache_stats['total_listings']}\n"
        f"• Errors: {cache_stats['errors']}\n"
        f"• Last Refresh: {cache_stats['last_refresh'] or 'Never'}\n\n"
        f"<b>Your Subscriptions:</b> {len(user_subs)}\n"
    )
    
    await update.message.reply_text(stats_text, parse_mode=ParseMode.HTML)


# --- Subscription: Guided Flow ---

async def subscribe_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start guided subscription flow."""
    await update.message.reply_text(
        "🎯 <b>Let's set up your subscription!</b>\n\n"
        "Step 1/6: Which state(s) are you interested in?\n"
        "Send comma-separated states (e.g., <code>Florida, Texas, California</code>)\n\n"
        "Or type /cancel to abort.",
        parse_mode=ParseMode.HTML,
    )
    return LOCATION


async def subscribe_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle location input."""
    locations_str = update.message.text
    all_valid, valid, invalid = validate_locations(locations_str)
    
    if not all_valid:
        await update.message.reply_text(
            f"❌ Invalid locations: <code>{', '.join(invalid)}</code>\n\n"
            f"Valid states are: {', '.join(LOCATIONS[:10])}...\n"
            f"Please try again or /cancel",
            parse_mode=ParseMode.HTML,
        )
        return LOCATION
    
    context.user_data['locations'] = ",".join(valid)
    
    await update.message.reply_text(
        f"✅ Locations: <b>{', '.join(valid)}</b>\n\n"
        f"Step 2/6: Which categories?\n"
        f"Options: <code>{', '.join(CATEGORIES)}</code>\n"
        f"Send comma-separated (e.g., <code>Restaurants, Retail</code>)",
        parse_mode=ParseMode.HTML,
    )
    return CATEGORY


async def subscribe_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle category input."""
    categories_str = update.message.text
    all_valid, valid, invalid = validate_categories(categories_str)
    
    if not all_valid:
        await update.message.reply_text(
            f"❌ Invalid categories: <code>{', '.join(invalid)}</code>\n\n"
            f"Valid categories: <code>{', '.join(CATEGORIES)}</code>\n"
            f"Please try again or /cancel",
            parse_mode=ParseMode.HTML,
        )
        return CATEGORY
    
    context.user_data['categories'] = ",".join(valid)
    
    await update.message.reply_text(
        f"✅ Categories: <b>{', '.join(valid)}</b>\n\n"
        f"Step 3/6: Minimum price?\n"
        f"Send a number (e.g., <code>100000</code> for $100,000)",
        parse_mode=ParseMode.HTML,
    )
    return MIN_PRICE


async def subscribe_min_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle minimum price input."""
    try:
        min_price = int(update.message.text.replace(",", "").replace("$", ""))
        
        if min_price < 0:
            raise ValueError("Negative price")
        
        context.user_data['min_price'] = min_price
        
        await update.message.reply_text(
            f"✅ Min Price: <b>${min_price:,}</b>\n\n"
            f"Step 4/6: Maximum price?\n"
            f"Send a number (e.g., <code>1000000</code> for $1M)",
            parse_mode=ParseMode.HTML,
        )
        return MAX_PRICE
        
    except ValueError:
        await update.message.reply_text(
            "❌ Please send a valid number (e.g., 100000)\n"
            "Try again or /cancel",
            parse_mode=ParseMode.HTML,
        )
        return MIN_PRICE


async def subscribe_max_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle maximum price input."""
    try:
        max_price = int(update.message.text.replace(",", "").replace("$", ""))
        min_price = context.user_data['min_price']
        
        is_valid, error = validate_price_range(min_price, max_price)
        if not is_valid:
            await update.message.reply_text(
                f"❌ {error}\nTry again or /cancel",
                parse_mode=ParseMode.HTML,
            )
            return MAX_PRICE
        
        context.user_data['max_price'] = max_price
        
        await update.message.reply_text(
            f"✅ Max Price: <b>${max_price:,}</b>\n\n"
            f"Step 5/6: Minimum ROI (%)?\n"
            f"Send a number (e.g., <code>15</code> for 15%)",
            parse_mode=ParseMode.HTML,
        )
        return MIN_ROI
        
    except ValueError:
        await update.message.reply_text(
            "❌ Please send a valid number\nTry again or /cancel",
            parse_mode=ParseMode.HTML,
        )
        return MAX_PRICE


async def subscribe_min_roi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle minimum ROI input."""
    try:
        min_roi = float(update.message.text.replace("%", ""))
        
        is_valid, error = validate_roi(min_roi)
        if not is_valid:
            await update.message.reply_text(
                f"❌ {error}\nTry again or /cancel",
                parse_mode=ParseMode.HTML,
            )
            return MIN_ROI
        
        context.user_data['min_roi'] = min_roi
        
        await update.message.reply_text(
            f"✅ Min ROI: <b>{min_roi}%</b>\n\n"
            f"Step 6/6: Minimum annual cash flow?\n"
            f"Send a number (e.g., <code>50000</code> for $50,000/year)",
            parse_mode=ParseMode.HTML,
        )
        return MIN_CASHFLOW
        
    except ValueError:
        await update.message.reply_text(
            "❌ Please send a valid number\nTry again or /cancel",
            parse_mode=ParseMode.HTML,
        )
        return MIN_ROI


async def subscribe_min_cashflow(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle minimum cashflow input and create subscription."""
    try:
        min_cashflow = float(update.message.text.replace(",", "").replace("$", ""))
        
        is_valid, error = validate_cashflow(min_cashflow)
        if not is_valid:
            await update.message.reply_text(
                f"❌ {error}\nTry again or /cancel",
                parse_mode=ParseMode.HTML,
            )
            return MIN_CASHFLOW
        
        # Create subscription
        success, message = create_subscription(
            user_id=update.effective_user.id,
            locations=context.user_data['locations'],
            categories=context.user_data['categories'],
            min_price=context.user_data['min_price'],
            max_price=context.user_data['max_price'],
            min_roi=context.user_data['min_roi'],
            min_cashflow=min_cashflow,
        )
        
        if success:
            summary = (
                "🎉 <b>Subscription Created!</b>\n\n"
                f"📍 Locations: {context.user_data['locations']}\n"
                f"🏪 Categories: {context.user_data['categories']}\n"
                f"💰 Price: ${context.user_data['min_price']:,} – ${context.user_data['max_price']:,}\n"
                f"📈 Min ROI: {context.user_data['min_roi']}%\n"
                f"💵 Min Cash Flow: ${min_cashflow:,}/yr\n\n"
                f"You'll receive weekly alerts every Monday! 📧"
            )
        else:
            summary = f"❌ {message}"
        
        await update.message.reply_text(summary, parse_mode=ParseMode.HTML)
        context.user_data.clear()
        return ConversationHandler.END
        
    except ValueError:
        await update.message.reply_text(
            "❌ Please send a valid number\nTry again or /cancel",
            parse_mode=ParseMode.HTML,
        )
        return MIN_CASHFLOW


async def subscribe_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel subscription flow."""
    context.user_data.clear()
    await update.message.reply_text(
        "❌ Subscription cancelled. Use /subscribe to try again.",
        parse_mode=ParseMode.HTML,
    )
    return ConversationHandler.END


# --- Quick Subscribe (Command-based) ---

async def subscribe_quick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle quick subscription via command args."""
    args = context.args
    
    if len(args) < 6:
        await update.message.reply_text(
            "<b>Quick Subscribe Format:</b>\n"
            "/subscribe_quick &lt;locations&gt; &lt;categories&gt; &lt;min_price&gt; &lt;max_price&gt; &lt;min_roi&gt; &lt;min_cashflow&gt;\n\n"
            "<b>Example:</b>\n"
            "<code>/subscribe_quick Florida,Texas,California Restaurants,Retail 100000 1000000 10 50000</code>\n\n"
            "Or use /subscribe for guided setup.",
            parse_mode=ParseMode.HTML,
        )
        return
    
    try:
        # Parse arguments
        locations_str = args[0]
        categories_str = args[1]
        min_price = int(args[2])
        max_price = int(args[3])
        min_roi = float(args[4])
        min_cashflow = float(args[5])
        
        # Validate
        loc_valid, valid_locs, invalid_locs = validate_locations(locations_str)
        cat_valid, valid_cats, invalid_cats = validate_categories(categories_str)
        
        errors = []
        
        if not loc_valid:
            errors.append(f"Invalid locations: {', '.join(invalid_locs)}")
        
        if not cat_valid:
            errors.append(f"Invalid categories: {', '.join(invalid_cats)}")
        
        price_valid, price_error = validate_price_range(min_price, max_price)
        if not price_valid:
            errors.append(price_error)
        
        roi_valid, roi_error = validate_roi(min_roi)
        if not roi_valid:
            errors.append(roi_error)
        
        cf_valid, cf_error = validate_cashflow(min_cashflow)
        if not cf_valid:
            errors.append(cf_error)
        
        if errors:
            await update.message.reply_text(
                "❌ <b>Validation Errors:</b>\n" + "\n".join(f"• {e}" for e in errors),
                parse_mode=ParseMode.HTML,
            )
            return
        
        # Create subscription
        success, message = create_subscription(
            user_id=update.effective_user.id,
            locations=",".join(valid_locs),
            categories=",".join(valid_cats),
            min_price=min_price,
            max_price=max_price,
            min_roi=min_roi,
            min_cashflow=min_cashflow,
        )
        
        if success:
            await update.message.reply_text(
                f"✅ {message}\n"
                f"You'll receive weekly alerts every Monday!",
                parse_mode=ParseMode.HTML,
            )
        else:
            await update.message.reply_text(f"❌ {message}", parse_mode=ParseMode.HTML)
        
    except (ValueError, IndexError) as e:
        await update.message.reply_text(
            f"❌ Invalid format. Use /subscribe_quick without arguments to see example.",
            parse_mode=ParseMode.HTML,
        )


# --- View Subscriptions ---

async def mysubscriptions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /mysubscriptions command."""
    subs = get_user_subscriptions(update.effective_user.id)
    
    if not subs:
        await update.message.reply_text(
            "📭 <b>No Active Subscriptions</b>\n\n"
            "Use /subscribe to create one!",
            parse_mode=ParseMode.HTML,
        )
        return
    
    text = f"📝 <b>Your Subscriptions ({len(subs)}):</b>\n\n"
    
    for sub in subs:
        text += format_subscription(sub) + "\n"
    
    text += "Use /unsubscribe to remove subscriptions."
    
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)


# --- Unsubscribe ---

async def unsubscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /unsubscribe command."""
    subs = get_user_subscriptions(update.effective_user.id)
    
    if not subs:
        await update.message.reply_text(
            "📭 You have no active subscriptions.",
            parse_mode=ParseMode.HTML,
        )
        return
    
    # Create keyboard with subscription options
    keyboard = []
    for sub in subs:
        button_text = f"#{sub.id}: {sub.locations[:30]}... | {sub.categories[:20]}..."
        keyboard.append([
            InlineKeyboardButton(button_text, callback_data=f"unsub_{sub.id}")
        ])
    
    keyboard.append([
        InlineKeyboardButton("🗑️ Delete All", callback_data="unsub_all")
    ])
    
    await update.message.reply_text(
        "Select a subscription to delete:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.HTML,
    )


# --- Button Handler ---

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline button callbacks."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    # Handle category browsing
    if data.startswith("cat_"):
        category = data[4:]
        await handle_category_browse(query, context.bot, category)
    
    # Handle "All Recent"
    elif data == "all_recent":
        await handle_all_recent(query, context.bot)
    
    # Handle "My Subscriptions" from start menu
    elif data == "my_subs":
        subs = get_user_subscriptions(query.from_user.id)
        
        if not subs:
            await query.edit_message_text(
                "📭 <b>No Active Subscriptions</b>\n\n"
                "Use /subscribe to create one!",
                parse_mode=ParseMode.HTML,
            )
        else:
            text = f"📝 <b>Your Subscriptions ({len(subs)}):</b>\n\n"
            for sub in subs:
                text += format_subscription(sub) + "\n"
            text += "Use /unsubscribe to remove subscriptions."
            
            await query.edit_message_text(text, parse_mode=ParseMode.HTML)
    
    # Handle unsubscribe
    elif data.startswith("unsub_"):
        await handle_unsubscribe(query, data)


async def handle_category_browse(query, bot: Bot, category: str):
    """Handle category browsing."""
    await query.edit_message_text(
        f"🔍 Loading <b>{category}</b> listings...",
        parse_mode=ParseMode.HTML,
    )
    
    # Ensure cache is fresh
    if cache.needs_refresh():
        await cache.refresh(
            LOCATIONS[:settings.cache_max_states],
            CATEGORIES
        )
    
    # Collect listings
    results = []
    for location in LOCATIONS[:settings.cache_max_states]:
        listings = cache.get(location, category)
        results.extend(listings)
    
    # Sort by ROI
    results.sort(key=lambda x: x.get('roi_score', 0), reverse=True)
    
    await send_listings(bot, query.message.chat_id, results[:settings.listings_per_batch])


async def handle_all_recent(query, bot: Bot):
    """Handle 'All Recent' browsing."""
    await query.edit_message_text("🔍 Loading recent listings from top markets...")
    
    # Ensure cache is fresh
    if cache.needs_refresh():
        await cache.refresh(
            LOCATIONS[:settings.cache_max_states],
            CATEGORIES
        )
    
    # Get recent listings from all categories
    all_listings_dict = cache.get_all()
    recent = []
    
    for listings in all_listings_dict.values():
        recent.extend(listings[:3])  # Top 3 from each
    
    # Sort by ROI
    recent.sort(key=lambda x: x.get('roi_score', 0), reverse=True)
    
    await send_listings(bot, query.message.chat_id, recent[:settings.listings_per_batch])


async def handle_unsubscribe(query, data: str):
    """Handle unsubscribe button clicks."""
    user_id = query.from_user.id
    
    if data == "unsub_all":
        success, message = delete_all_user_subscriptions(user_id)
        await query.edit_message_text(
            f"{'✅' if success else '❌'} {message}",
            parse_mode=ParseMode.HTML,
        )
    else:
        # Extract subscription ID
        sub_id = int(data.split("_")[1])
        success, message = delete_subscription(sub_id, user_id)
        await query.edit_message_text(
            f"{'✅' if success else '❌'} {message}",
            parse_mode=ParseMode.HTML,
        )


# --- Send Listings ---

async def send_listings(bot: Bot, chat_id: int, listings: List[Dict]):
    """Send listings to a chat."""
    if not listings:
        try:
            await bot.send_message(
                chat_id,
                "📭 No listings found matching your criteria right now.\n"
                "Try adjusting your filters or check back later!",
                parse_mode=ParseMode.HTML,
            )
        except TelegramError as e:
            logger.error(f"Failed to send 'no listings' message: {e}")
        return
    
    sent_count = 0
    
    for listing in listings[:settings.max_results_per_query]:
        listing_id = get_listing_id(listing)
        
        # Check if already sent
        if is_listing_sent(listing_id, chat_id):
            continue
        
        try:
            text = format_listing(listing)
            await bot.send_message(
                chat_id=chat_id,
                text=text,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
            )
            
            # Mark as sent
            mark_listing_sent(listing_id, chat_id)
            sent_count += 1
            
            # Rate limiting
            await asyncio.sleep(settings.send_delay_seconds)
            
        except TelegramError as e:
            logger.error(f"Failed to send listing {listing_id}: {e}")
            continue
    
    logger.info(f"Sent {sent_count} listings to chat {chat_id}")


# --- Weekly Alerts ---

async def weekly_alerts(context: ContextTypes.DEFAULT_TYPE):
    """Send weekly alerts to all subscribed users."""
    logger.info("Starting weekly alerts job...")
    
    # Refresh cache first
    logger.info("Refreshing cache for weekly alerts...")
    stats = await cache.refresh(
        LOCATIONS[:settings.cache_max_states],
        CATEGORIES
    )
    logger.info(f"Cache refresh complete: {stats}")
    
    # Get all active subscriptions
    subscriptions = get_all_active_subscriptions()
    logger.info(f"Found {len(subscriptions)} active subscriptions")
    
    total_sent = 0
    
    for sub in subscriptions:
        try:
            # Get matching listings
            user_locs = [normalize(loc) for loc in sub.locations.split(",")]
            user_cats = [normalize(cat) for cat in sub.categories.split(",")]
            
            matches = []
            
            for location in user_locs:
                for category in user_cats:
                    listings = cache.get(location, category)
                    filtered = filter_listings_by_subscription(listings, sub)
                    
                    # Filter out already sent
                    for listing in filtered:
                        listing_id = get_listing_id(listing)
                        if not is_listing_sent(listing_id, sub.user_id):
                            matches.append(listing)
            
            # Remove duplicates
            seen_ids = set()
            unique_matches = []
            for listing in matches:
                listing_id = get_listing_id(listing)
                if listing_id not in seen_ids:
                    seen_ids.add(listing_id)
                    unique_matches.append(listing)
            
            # Send matches
            if unique_matches:
                try:
                    await context.bot.send_message(
                        sub.user_id,
                        f"🎉 <b>{len(unique_matches)} New Matches This Week!</b>\n\n"
                        f"Here are businesses matching your criteria:",
                        parse_mode=ParseMode.HTML,
                    )
                    await send_listings(context.bot, sub.user_id, unique_matches)
                    total_sent += len(unique_matches)
                    logger.info(f"Sent {len(unique_matches)} listings to user {sub.user_id}")
                    
                except TelegramError as e:
                    logger.error(f"Failed to send weekly alert to user {sub.user_id}: {e}")
            else:
                # Optionally notify user there are no new matches
                try:
                    await context.bot.send_message(
                        sub.user_id,
                        "📭 <b>Weekly Update</b>\n\n"
                        "No new listings matching your criteria this week.\n"
                        "We'll keep searching!",
                        parse_mode=ParseMode.HTML,
                    )
                except TelegramError as e:
                    logger.error(f"Failed to send 'no matches' alert to user {sub.user_id}: {e}")
            
        except Exception as e:
            logger.error(f"Error processing subscription {sub.id}: {e}")
            continue
    
    logger.info(f"Weekly alerts complete. Sent {total_sent} total listings.")


# --- Cache Refresh Job ---

async def cache_refresh_job(context: ContextTypes.DEFAULT_TYPE):
    """Periodic cache refresh job."""
    logger.info("Running scheduled cache refresh...")
    stats = await cache.refresh(
        LOCATIONS[:settings.cache_max_states],
        CATEGORIES
    )
    logger.info(f"Scheduled cache refresh complete: {stats}")


# --- Main ---

def main():
    """Start the bot."""
    logger.info("Initializing bot...")
    
    # Initialize database
    init_db()
    
    # Build application
    app = Application.builder().token(settings.telegram_token).build()
    
    # Add handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("subscribe_quick", subscribe_quick))
    app.add_handler(CommandHandler("mysubscriptions", mysubscriptions))
    app.add_handler(CommandHandler("unsubscribe", unsubscribe))
    
    # Guided subscription conversation
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("subscribe", subscribe_start)],
        states={
            LOCATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, subscribe_location)],
            CATEGORY: [MessageHandler(filters.TEXT & ~filters.COMMAND, subscribe_category)],
            MIN_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, subscribe_min_price)],
            MAX_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, subscribe_max_price)],
            MIN_ROI: [MessageHandler(filters.TEXT & ~filters.COMMAND, subscribe_min_roi)],
            MIN_CASHFLOW: [MessageHandler(filters.TEXT & ~filters.COMMAND, subscribe_min_cashflow)],
        },
        fallbacks=[CommandHandler("cancel", subscribe_cancel)],
    )
    app.add_handler(conv_handler)
    
    # Callback query handler
    app.add_handler(CallbackQueryHandler(button_handler))
    
    # Schedule weekly alerts (Mondays at configured time)
    alert_time = time(hour=settings.weekly_alert_hour, minute=0, second=0)
    app.job_queue.run_daily(
        weekly_alerts,
        time=alert_time,
        days=(settings.weekly_alert_day,),
        name="weekly_alerts",
    )
    
    # Test alert (runs shortly after startup)
    app.job_queue.run_once(
        weekly_alerts,
        when=settings.test_alert_delay,
        name="test_alert",
    )
    
    # Schedule cache refresh (every 6 hours by default)
    app.job_queue.run_repeating(
        cache_refresh_job,
        interval=settings.cache_ttl_seconds,
        first=60,  # First run after 60 seconds
        name="cache_refresh",
    )
    
    logger.info("Bot started! Press Ctrl+C to stop.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
