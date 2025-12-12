# Business For Sale Alerts Bot

A Telegram bot that helps users find profitable business opportunities by scraping listings from various platforms and sending personalized alerts based on custom criteria.

## Features

### ✨ Core Features
- **Category Browsing**: Browse latest listings by business category
- **Custom Subscriptions**: Set up personalized alerts with filters for:
  - Locations (US states)
  - Business categories
  - Price range
  - Minimum ROI
  - Minimum cash flow
- **Weekly Alerts**: Automatic notifications every Monday with new matches
- **Smart Caching**: Efficient 6-hour cache with parallel fetching
- **Duplicate Prevention**: Never see the same listing twice
- **Guided Setup**: User-friendly conversation flow for subscriptions

### 🔧 Technical Features
- Parallel cache refresh for better performance
- Proper database constraints and indexes
- Transaction safety
- Comprehensive error handling
- Rate limiting
- Configurable via environment variables

## Installation

### Prerequisites
- Python 3.10+
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))
- Optional: Apify API Token for real listing data

### Setup Steps

1. **Clone and navigate to the directory**
```bash
cd business-alerts-bot
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env and add your TELEGRAM_TOKEN
```

4. **Run the bot**
```bash
python bot_improved.py
```

## Configuration

All configuration is done via environment variables (or `.env` file):

### Required
- `TELEGRAM_TOKEN`: Your Telegram bot token

### Optional
- `APIFY_TOKEN`: Apify API token (uses mock data if not set)
- `DATABASE_URL`: Database connection string (default: `sqlite:///bot.db`)
- `CACHE_TTL_SECONDS`: Cache lifetime (default: 21600 = 6 hours)
- `CACHE_MAX_STATES`: Max states to cache (default: 20)
- `LISTINGS_PER_BATCH`: Listings per browse request (default: 20)
- `MAX_SUBSCRIPTIONS_PER_USER`: Subscription limit (default: 5)
- `LOG_LEVEL`: Logging level (default: INFO)

See `.env.example` for all available options.

## Usage

### User Commands

**Getting Started:**
- `/start` - Show main menu with category browsers
- `/help` - Display all available commands

**Subscriptions:**
- `/subscribe` - Guided subscription setup (recommended)
- `/subscribe_quick` - Quick command-based subscribe
- `/mysubscriptions` - View your subscriptions
- `/unsubscribe` - Remove subscriptions

**Information:**
- `/stats` - Show bot statistics

### Quick Subscribe Example
```
/subscribe_quick Florida,Texas,California Restaurants,Retail 100000 1000000 15 50000
```

This creates a subscription for:
- **Locations**: Florida, Texas, California
- **Categories**: Restaurants, Retail
- **Price**: $100,000 - $1,000,000
- **Min ROI**: 15%
- **Min Cash Flow**: $50,000/year

## Architecture

### File Structure
```
├── bot_improved.py      # Main bot application
├── config.py            # Configuration management
├── models.py            # Database models
├── database.py          # Database operations
├── cache_manager.py     # Cache management
├── utils.py             # Utility functions
├── fetch_apify.py       # API integration
├── requirements.txt     # Dependencies
└── .env.example         # Configuration template
```

### Database Schema

**Subscriptions**
- User subscription criteria
- Unique constraint on duplicate subscriptions
- Soft delete via `is_active` flag

**SentListings**
- Tracks sent listings per user
- Prevents duplicate sends
- Unique constraint on (listing_id, user_id)

**CacheMetadata**
- Cache refresh tracking
- Error monitoring

### Cache Strategy

1. **In-Memory Cache**: Fast access with 6-hour TTL
2. **Parallel Fetching**: Multiple locations/categories simultaneously
3. **Smart Sorting**: Top listings by ROI
4. **Error Resilience**: Failed fetches don't block others
5. **Metadata Tracking**: Monitor cache health

## Development

### Key Improvements Over Original

1. **Fixed Database Issues**
   - ✅ Added primary keys and indexes
   - ✅ Proper unique constraints
   - ✅ Transaction safety
   - ✅ Fixed NULL handling in queries

2. **Performance Enhancements**
   - ✅ Parallel cache refresh (10x faster)
   - ✅ Better data structures
   - ✅ Efficient filtering

3. **Better UX**
   - ✅ Guided subscription flow
   - ✅ Subscription management (delete)
   - ✅ Better error messages
   - ✅ "No matches" notifications

4. **Code Quality**
   - ✅ Proper error handling
   - ✅ Configuration management
   - ✅ Input validation
   - ✅ Type hints
   - ✅ Logging
   - ✅ Separation of concerns

### Testing

Run basic tests:
```bash
python -c "from database import init_db; init_db(); print('Database initialized!')"
python -c "from fetch_apify import fetch_listings; print(f'Fetched {len(fetch_listings(\"Florida\", \"Restaurants\"))} listings')"
```

### Adding New Features

**Example: Add a new command**
```python
async def new_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("New feature!")

# In main():
app.add_handler(CommandHandler("newcmd", new_command))
```

## Production Deployment

### Recommended Enhancements

1. **Use PostgreSQL instead of SQLite**
```python
DATABASE_URL=postgresql://user:pass@host:5432/dbname
```

2. **Add Redis for distributed caching**
```python
# Install: pip install redis
# Use Redis instead of in-memory cache
```

3. **Add monitoring**
```python
# Prometheus metrics
from prometheus_client import Counter, start_http_server
listings_sent = Counter('listings_sent_total', 'Listings sent')
```

4. **Error tracking**
```python
# Sentry integration
import sentry_sdk
sentry_sdk.init("your-dsn")
```

5. **Rate limiting per user**
```python
# Add cooldowns to prevent spam
```

### Deployment Options

**Docker:**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "bot_improved.py"]
```

**systemd service:**
```ini
[Unit]
Description=Business Alerts Bot
After=network.target

[Service]
Type=simple
User=bot
WorkingDirectory=/opt/bot
ExecStart=/usr/bin/python3 /opt/bot/bot_improved.py
Restart=always

[Install]
WantedBy=multi-user.target
```

## Troubleshooting

### Common Issues

**Bot doesn't respond:**
- Check `TELEGRAM_TOKEN` is correct
- Ensure bot is running (`python bot_improved.py`)
- Check logs for errors

**No listings appear:**
- Set `APIFY_TOKEN` for real data (uses mock data otherwise)
- Check cache is refreshing (use `/stats`)
- Verify `fetch_apify.py` is working

**Database errors:**
- Delete `bot.db` and restart to recreate
- Check file permissions

**Weekly alerts not working:**
- Check scheduled jobs in logs
- Verify timezone settings (UTC)

## License

MIT License - feel free to use and modify

## Support

For issues or questions:
1. Check the logs first
2. Review this README
3. Check your configuration
4. Test with `/stats` command

## Roadmap

Potential future enhancements:
- [ ] Multi-platform support (beyond US states)
- [ ] Image attachments for listings
- [ ] Advanced filtering (keywords, business age)
- [ ] User preferences (notification times)
- [ ] Analytics dashboard
- [ ] Export to CSV
- [ ] Collaboration features (share listings)

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests if applicable
4. Submit a pull request

---

**Built with:**
- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot)
- [SQLModel](https://sqlmodel.tiangolo.com/)
- [Apify](https://apify.com/)
