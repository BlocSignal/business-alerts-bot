# Quick Deployment Commands

## 🚀 Deploy to Render in 3 Steps

### Step 1: Push to GitHub
```bash
# Initialize git (if not already done)
git init

# Add all files
git add .

# Commit
git commit -m "Initial deployment"

# Add your GitHub repo (replace with your username)
git remote add origin https://github.com/YOUR_USERNAME/business-alerts-bot.git

# Push
git push -u origin main
```

### Step 2: Connect to Render
1. Go to [render.com](https://render.com)
2. Sign in with GitHub
3. Click "New +" → "Blueprint"
4. Select your repository
5. Render auto-detects `render.yaml`
6. Click "Apply"

### Step 3: Add Secrets
1. In Render dashboard, find your service
2. Go to "Environment" tab
3. Add:
   ```
   TELEGRAM_TOKEN = your_bot_token_here
   ```
4. Click "Save Changes"

**Done!** Your bot is now live 🎉

---

## 🔄 Update Your Bot

After making changes:

```bash
git add .
git commit -m "Updated bot"
git push origin main
```

Render automatically deploys the new version!

---

## 🐳 Run Locally with Docker

```bash
# Create .env file first
cp .env.example .env
# Edit .env and add your TELEGRAM_TOKEN

# Build and run
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

---

## 🧪 Test Before Deploy

```bash
# Install dependencies
pip install -r requirements.txt

# Run tests
python test_bot.py

# Run bot locally
python bot_improved.py
```

---

## 📊 Check Deployment Status

1. Render Dashboard → Your Service
2. Check "Logs" tab
3. Look for: `INFO - Bot started!`
4. Test in Telegram: `/start`

---

## ⚡ Quick Fixes

**Bot not responding?**
```bash
# Check Render logs
# Restart service in Render dashboard
```

**Need to change token?**
```bash
# Render Dashboard → Environment
# Update TELEGRAM_TOKEN
# Service auto-restarts
```

**Database issues?**
```bash
# Add persistent disk in Render
# See DEPLOYMENT.md for details
```

---

## 📚 Full Guides

- **DEPLOYMENT.md** - Complete step-by-step guide
- **README.md** - Full documentation
- **QUICKSTART.md** - Local setup guide

---

## 🆘 Need Help?

1. Check Render logs first
2. Review DEPLOYMENT.md
3. Verify TELEGRAM_TOKEN is set
4. Test locally with `python bot_improved.py`

---

**Your bot should be running at:** `https://YOUR-APP-NAME.onrender.com`

(Note: Bots don't need HTTP - this is just where Render hosts it)
