# 🇧🇩 Bangla Breaking News Bot

Telegram Channel-এ স্বয়ংক্রিয়ভাবে বাংলা Breaking News পাঠায়।

## সেটআপ

### ১. config.py এ এই ৩টা জিনিস বদলাও:
- `BOT_TOKEN` → @BotFather থেকে নাও
- `CHANNEL_ID` → তোমার channel username (যেমন @mybdnews)
- `UNSPLASH_KEY` → https://unsplash.com/developers থেকে নাও

### ২. Railway-তে Deploy:
1. GitHub-এ repo তৈরি করে এই ফাইলগুলো upload করো
2. railway.app → New Project → Deploy from GitHub
3. Variables-এ কিছু লাগবে না (config.py-তেই আছে)
4. Deploy!

## ফাইল পরিচিতি
- `config.py` → সব settings এখানে
- `news_bot.py` → মূল bot কোড
- `requirements.txt` → Python packages
- `Procfile` → Railway কে বলে কীভাবে চালাতে হবে
- `railway.toml` → Railway config
