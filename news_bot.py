import feedparser, schedule, time, json, os, asyncio, requests
from telegram import Bot
from telegram.constants import ParseMode
from config import BOT_TOKEN, CHANNEL_ID, RSS_FEEDS, CHECK_INTERVAL, UNSPLASH_KEY

SEEN_FILE = "seen_news.json"

def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r") as f:
            return json.load(f)
    return []

def save_seen(seen):
    with open(SEEN_FILE, "w") as f:
        json.dump(seen[-500:], f)

def get_rss_image(entry):
    media = entry.get("media_content", [])
    if media and media[0].get("url"):
        return media[0]["url"]
    for enc in entry.get("enclosures", []):
        if enc.get("type", "").startswith("image"):
            return enc.get("href") or enc.get("url")
    thumb = entry.get("media_thumbnail", [])
    if thumb and thumb[0].get("url"):
        return thumb[0]["url"]
    return None

def get_unsplash_image(keyword):
    try:
        url = "https://api.unsplash.com/search/photos"
        params = {
            "query": keyword,
            "per_page": 1,
            "orientation": "landscape",
            "client_id": UNSPLASH_KEY
        }
        r = requests.get(url, params=params, timeout=8)
        data = r.json()
        results = data.get("results", [])
        if results:
            return results[0]["urls"]["regular"]
    except Exception as e:
        print(f"Unsplash error: {e}")
    return None

def extract_keyword(title):
    stop_bn = ["এর","এবং","বা","না","হয়","করে","থেকে","সাথে","জন্য","তার","আর","কে","তে","যে","এই","সে"]
    words = title.split()
    clean = [w for w in words if w not in stop_bn][:3]
    return " ".join(clean) if clean else "news bangladesh"

def format_caption(entry, source_name):
    title   = entry.get("title", "").strip()
    link    = entry.get("link", "").strip()
    summary = entry.get("summary", "")[:250].strip()
    msg  = f"🔴 *Breaking News*\n\n"
    msg += f"📰 {title}\n\n"
    if summary:
        msg += f"_{summary}..._\n\n"
    msg += f"🔗 [সম্পূর্ণ পড়ুন]({link})\n"
    msg += f"📡 সূত্র: {source_name}"
    return msg

async def send_news():
    bot = Bot(token=BOT_TOKEN)
    seen = load_seen()
    new_count = 0

    for source_name, feed_url in RSS_FEEDS.items():
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:5]:
                uid = entry.get("id") or entry.get("link")
                if uid in seen:
                    continue

                caption   = format_caption(entry, source_name)
                title     = entry.get("title", "")
                image_url = get_rss_image(entry)
                if not image_url:
                    keyword   = extract_keyword(title)
                    image_url = get_unsplash_image(keyword)

                try:
                    if image_url:
                        await bot.send_photo(
                            chat_id=CHANNEL_ID,
                            photo=image_url,
                            caption=caption,
                            parse_mode=ParseMode.MARKDOWN
                        )
                    else:
                        await bot.send_message(
                            chat_id=CHANNEL_ID,
                            text=caption,
                            parse_mode=ParseMode.MARKDOWN,
                            disable_web_page_preview=False
                        )
                    seen.append(uid)
                    new_count += 1
                    await asyncio.sleep(3)
                except Exception as e:
                    print(f"Send error [{source_name}]: {e}")

        except Exception as e:
            print(f"Feed error [{source_name}]: {e}")

    save_seen(seen)
    print(f"✅ {new_count} নিউজ পাঠানো হয়েছে।")

def run_bot():
    print("🤖 Breaking News Bot চালু হয়েছে...")
    asyncio.run(send_news())
    schedule.every(CHECK_INTERVAL).minutes.do(
        lambda: asyncio.run(send_news())
    )
    while True:
        schedule.run_pending()
        time.sleep(30)

if __name__ == "__main__":
    run_bot()
