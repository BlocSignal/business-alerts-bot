# Deployment Guide: GitHub + Render

This guide shows you how to host your bot on GitHub and deploy it to Render.com for free!

## 📋 Prerequisites

- GitHub account (free)
- Render account (free) - Sign up at [render.com](https://render.com)
- Telegram Bot Token from @BotFather
- Optional: Apify Token for real data

## 🚀 Step-by-Step Deployment

### Step 1: Push to GitHub

1. **Create a new GitHub repository**
   - Go to [github.com/new](https://github.com/new)
   - Name it: `business-alerts-bot` (or your choice)
   - Make it Private or Public (your choice)
   - Don't initialize with README (we have files)
   - Click "Create repository"

2. **Upload your files to GitHub**
   
   **Option A: Using Git (Command Line)**
   ```bash
   # Navigate to your bot directory
   cd /path/to/bot
   
   # Initialize git
   git init
   
   # Add all files
   git add .
   
   # Make first commit
   git commit -m "Initial commit: Refactored bot with all improvements"
   
   # Add GitHub remote (replace with your username/repo)
   git remote add origin https://github.com/YOUR_USERNAME/business-alerts-bot.git
   
   # Push to GitHub
   git branch -M main
   git push -u origin main
   ```
   
   **Option B: Using GitHub Web Interface**
   - On your new repo page, click "uploading an existing file"
   - Drag and drop all files (or click to browse)
   - Click "Commit changes"

3. **Verify files are uploaded**
   - You should see all `.py`, `.md`, `.txt` files
   - `.env.example` should be there
   - `.env` should NOT be there (ignored by .gitignore)

### Step 2: Deploy to Render

#### Option A: Using render.yaml (Recommended - Automatic)

1. **Sign up/Login to Render**
   - Go to [render.com](https://render.com)
   - Sign up with GitHub (easiest)

2. **Create New Blueprint**
   - Dashboard → "New" → "Blueprint"
   - Connect your GitHub account if not already
   - Select your `business-alerts-bot` repository
   - Render will auto-detect `render.yaml`
   - Click "Apply"

3. **Configure Environment Variables**
   - In Render dashboard, find your service
   - Go to "Environment" tab
   - Add your secrets:
     ```
     TELEGRAM_TOKEN = your_telegram_bot_token_here
     APIFY_TOKEN = your_apify_token_here (optional)
     ```
   - Click "Save Changes"

4. **Deploy!**
   - Render will automatically build and deploy
   - Wait 2-5 minutes for first deployment
   - Check logs for "Bot started!"

#### Option B: Manual Setup (Alternative)

1. **Create New Web Service** (or Background Worker)
   - Dashboard → "New" → "Background Worker"
   - Connect GitHub repository
   - Configure:
     - **Name**: business-alerts-bot
     - **Environment**: Docker
     - **Region**: Choose closest to you
     - **Branch**: main
     - **Plan**: Free (or paid for production)

2. **Environment Variables**
   - Add these in the Environment section:
     ```
     TELEGRAM_TOKEN = your_bot_token
     APIFY_TOKEN = your_apify_token (optional)
     DATABASE_URL = sqlite:////app/data/bot.db
     LOG_LEVEL = INFO
     ```

3. **Optional: Add Persistent Disk**
   - For production, add a disk to persist database
   - Name: bot-data
   - Mount Path: /app/data
   - Size: 1GB (free tier)

4. **Deploy**
   - Click "Create Web Service" or "Create Background Worker"
   - Wait for deployment to complete

### Step 3: Verify Deployment

1. **Check Logs**
   - In Render dashboard, click "Logs"
   - Look for:
     ```
     INFO - Database initialized
     INFO - Bot started! Press Ctrl+C to stop.
     ```

2. **Test Your Bot**
   - Open Telegram
   - Find your bot
   - Send `/start`
   - You should get the welcome message!

3. **Monitor**
   - Check Render logs regularly
   - Use `/stats` command in Telegram
   - Render will auto-restart if bot crashes

## 🔧 Configuration

### Environment Variables in Render

Set these in Render Dashboard → Your Service → Environment:

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| TELEGRAM_TOKEN | ✅ Yes | Bot token from @BotFather | 123456:ABCdef... |
| APIFY_TOKEN | ❌ No | For real listing data | apify_api_... |
| DATABASE_URL | ❌ No | Database path | sqlite:////app/data/bot.db |
| LOG_LEVEL | ❌ No | Logging verbosity | INFO |
| CACHE_TTL_SECONDS | ❌ No | Cache refresh interval | 21600 |

### Using Persistent Storage

For production, enable persistent disk:

1. In Render dashboard → Your service
2. Add Disk:
   - Name: `bot-data`
   - Mount Path: `/app/data`
   - Size: 1GB (or more)
3. Update `DATABASE_URL` to: `sqlite:////app/data/bot.db`
4. Redeploy

This ensures your database persists across deployments.

## 🔄 Auto-Deploy on Git Push

With render.yaml, deployments are automatic:

1. Make changes locally
2. Commit and push to GitHub:
   ```bash
   git add .
   git commit -m "Updated bot features"
   git push origin main
   ```
3. Render automatically deploys the new version
4. Check logs to verify successful deployment

## 💰 Cost Breakdown

### Free Tier (Perfect for testing)
- ✅ 750 hours/month (enough for 24/7)
- ✅ Automatic deploys
- ✅ Custom domains
- ⚠️ Spins down after 15 min inactivity
- ⚠️ Cold starts take ~30 seconds

### Starter Tier ($7/month - Recommended for production)
- ✅ Always on (no spin down)
- ✅ Persistent disk included
- ✅ More memory/CPU
- ✅ Faster deployments

### Free Tier Limitations Workaround

**Problem**: Free tier spins down after inactivity
**Solution**: Use a health check service (optional)

```bash
# Add to a cron job or use uptimerobot.com (free)
curl https://your-app.onrender.com
```

## 🗄️ Database Options

### SQLite (Default - Simple)
- ✅ Easy setup
- ✅ No external dependencies
- ⚠️ Requires persistent disk for production
- ⚠️ Single instance only

### PostgreSQL (Production Recommended)

1. **Add PostgreSQL in Render**
   - Dashboard → New → PostgreSQL
   - Name: bot-database
   - Plan: Free (1GB) or paid
   - Create database

2. **Update your bot**
   - In Render environment variables:
     ```
     DATABASE_URL = [Internal Database URL from Render]
     ```
   - No code changes needed! SQLModel works with PostgreSQL

3. **Update requirements.txt**
   ```
   # Add this line:
   psycopg2-binary>=2.9.0
   ```

## 🔍 Monitoring & Debugging

### Check Logs
```bash
# In Render dashboard
Logs tab → View real-time logs
```

### Common Issues

**Bot not responding:**
- Check Render logs for errors
- Verify TELEGRAM_TOKEN is set correctly
- Check bot is running (not spinning down)

**Database errors:**
- If using SQLite, ensure persistent disk is mounted
- Check DATABASE_URL points to /app/data/bot.db
- For PostgreSQL, verify connection string

**Cache not working:**
- Check APIFY_TOKEN if using real data
- Review logs for API errors
- Verify network connectivity

### Debug Mode
Enable detailed logging:
```
LOG_LEVEL = DEBUG
```

## 🚀 Advanced: Custom Domain

1. **Add Custom Domain in Render**
   - Your Service → Settings → Custom Domain
   - Add your domain
   - Update DNS records (Render provides instructions)

2. **Note**: Bots don't need custom domains
   - They connect to Telegram API, not receive HTTP requests
   - Custom domains useful if you add a web dashboard later

## 📊 Scaling

### Vertical Scaling (More Power)
- Upgrade Render plan for more CPU/RAM
- Starter: $7/month
- Standard: $25/month

### Horizontal Scaling (Multiple Instances)
**Warning**: Don't run multiple instances with SQLite!

If you need multiple instances:
1. Switch to PostgreSQL
2. Use Redis for distributed caching
3. Ensure proper locking mechanisms

## 🔒 Security Best Practices

### Environment Variables
- ✅ Never commit .env to GitHub
- ✅ Use Render's environment variables
- ✅ Rotate tokens periodically

### GitHub Repository
- ✅ Keep private for production bots
- ✅ Use .gitignore (already included)
- ✅ Review commits before pushing

### Monitoring
- ✅ Set up Render notifications
- ✅ Monitor logs for errors
- ✅ Use `/stats` command regularly

## 🔄 Backup Strategy

### Database Backups (SQLite)
```bash
# Download database from Render
# In Render Shell:
cp /app/data/bot.db /tmp/backup.db

# Or use the migration script locally
python migrate_database.py
```

### PostgreSQL Backups
- Render automatically backs up PostgreSQL databases
- Manual backups available in dashboard

## 📝 Deployment Checklist

Before deploying:
- [ ] All files pushed to GitHub
- [ ] .env not in repository
- [ ] TELEGRAM_TOKEN set in Render
- [ ] Database configured (SQLite or PostgreSQL)
- [ ] Persistent disk added (if using SQLite)
- [ ] render.yaml configured correctly
- [ ] Logs show "Bot started!"
- [ ] Tested bot responds to /start

## 🆘 Troubleshooting

### Deployment Failed
```bash
# Check Render build logs
# Common fixes:
1. Verify Dockerfile syntax
2. Check requirements.txt is valid
3. Ensure all files are in repository
4. Review render.yaml configuration
```

### Bot Offline
```bash
# Check if service is running in Render dashboard
# Restart if needed:
Dashboard → Your Service → Manual Deploy → Deploy Latest Commit
```

### Database Lost After Redeploy
```bash
# Solution: Add persistent disk
# Follow "Using Persistent Storage" section above
```

## 🎉 Success!

Your bot should now be:
- ✅ Running 24/7 on Render
- ✅ Auto-deploying from GitHub
- ✅ Backed up and monitored
- ✅ Accessible via Telegram

## 📚 Additional Resources

- [Render Documentation](https://render.com/docs)
- [Render Python Guide](https://render.com/docs/deploy-python)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [GitHub Docs](https://docs.github.com)

## 💡 Next Steps

1. Set up monitoring alerts in Render
2. Configure PostgreSQL for production
3. Add custom analytics
4. Implement rate limiting
5. Set up automated backups

---

Need help? Check the logs first, then review this guide!
