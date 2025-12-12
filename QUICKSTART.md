# Quick Start Guide

Get your Business Alerts Bot running in 5 minutes!

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Get Your Telegram Bot Token

1. Open Telegram and message [@BotFather](https://t.me/botfather)
2. Send `/newbot` and follow the prompts
3. Copy your bot token (looks like: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

## Step 3: Configure Environment

Create a `.env` file:

```bash
cp .env.example .env
```

Edit `.env` and add your token:

```
TELEGRAM_TOKEN=your_token_here
```

## Step 4: Run the Bot

```bash
python bot_improved.py
```

You should see:
```
INFO - Database initialized
INFO - Bot started! Press Ctrl+C to stop.
```

## Step 5: Test Your Bot

1. Open Telegram
2. Search for your bot by username
3. Send `/start`
4. Try browsing categories or setting up a subscription!

## What's Next?

### Using Real Listing Data

The bot currently uses mock data. To fetch real listings:

1. Sign up for [Apify](https://apify.com/)
2. Get your API token
3. Add to `.env`:
   ```
   APIFY_TOKEN=your_apify_token_here
   ```
4. Update `fetch_apify.py` with your actual actor IDs

### Customizing Settings

Edit `.env` to customize:
- `CACHE_TTL_SECONDS` - How often to refresh listings (default: 6 hours)
- `MAX_SUBSCRIPTIONS_PER_USER` - Subscription limit (default: 5)
- `LISTINGS_PER_BATCH` - Results per query (default: 20)

See `.env.example` for all options.

### Running Tests

Validate everything is working:

```bash
python test_bot.py
```

## Migrating from Old Version?

If you have an existing `bot.db` from the original code:

```bash
python migrate_database.py
```

This will:
- Create a backup of your database
- Migrate to the new schema
- Preserve all subscriptions and sent listings

## Troubleshooting

### "RuntimeError: Set TELEGRAM_TOKEN"
→ Make sure `.env` file exists and contains your token

### "No listings found"
→ Normal with mock data. Add `APIFY_TOKEN` for real data

### Database errors
→ Delete `bot.db` and restart to recreate the database

### Bot not responding
→ Check that your bot token is correct and the bot is running

## Common Commands

**For Users:**
- `/start` - Main menu
- `/subscribe` - Guided subscription setup
- `/mysubscriptions` - View subscriptions
- `/help` - Show all commands

**For Developers:**
- `python test_bot.py` - Run tests
- `python migrate_database.py` - Migrate database
- Check logs for errors and debugging

## Getting Help

1. Check the full [README.md](README.md) for detailed documentation
2. Review error messages in the console
3. Use `/stats` command to see bot status
4. Check that all dependencies are installed

## Tips

- Start with the guided `/subscribe` command (easier than quick subscribe)
- Use `/stats` to monitor cache status
- Weekly alerts run every Monday at 8 AM UTC
- Test alert runs 10 seconds after bot starts
- Listings are cached for 6 hours by default

## Production Deployment

For production use:
1. Use PostgreSQL instead of SQLite
2. Run behind a reverse proxy
3. Set up monitoring (Sentry, Prometheus)
4. Configure automatic restarts (systemd, Docker)
5. Implement rate limiting
6. Set up regular database backups

See [README.md](README.md#production-deployment) for details.

---

**That's it! Your bot should be running.** 🎉

Start by sending `/start` to your bot in Telegram!
