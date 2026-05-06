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
        url = media[0]["url"]
        if url.startswith("http"):
            return url
    for enc in entry.get("enclosures", []):
        if enc.get("type", "").startswith("image"):
            return enc.get("href") or enc.get("url")
    thumb = entry.get("media_thumbnail", [])
    if thumb and thumb[0].get("url"):
        return thumb[0]["url"]
    # summary থেকে img tag খোঁজো
    summary = entry.get("summary", "")
    if 'src="http' in summary:
        try:
            start = summary.index('src="') + 5
            end = summary.index('"', start)
            url = summary[start:end]
            if url.startswith("http"):
                return url
        except:
            pass
    return None

def extract_english_keyword(title):
    """বাংলা title থেকে ইংরেজি keyword বের করো Unsplash-এর জন্য"""
    keyword_map = {
        "রাজনীতি": "politics bangladesh",
        "নির্বাচন": "election voting",
        "অর্থনীতি": "economy finance",
        "ব্যবসা": "business economy",
        "খেলা": "sports",
        "ক্রিকেট": "cricket",
        "ফুটবল": "football",
        "আন্তর্জাতিক": "international world news",
        "যুদ্ধ": "conflict war",
        "প্রযুক্তি": "technology",
        "শিক্ষা": "education",
        "স্বাস্থ্য": "health medical",
        "পরিবেশ": "environment nature",
        "বন্যা": "flood disaster",
        "দুর্নীতি": "corruption",
        "সংসদ": "parliament government",
        "আদালত": "court justice",
        "পুলিশ": "police law",
        "সন্ত্রাস": "security",
        "তেল": "oil energy",
        "গ্যাস": "gas energy",
        "সাগর": "ocean sea",
    }
    for bn_word, en_keyword in keyword_map.items():
        if bn_word in title:
            return en_keyword
    return "bangladesh news"

def get_unsplash_image(keyword):
    try:
        url = "https://api.unsplash.com/search/photos"
        params = {
            "query": keyword,
            "per_page": 1,
            "orientation": "landscape",
            "client_id": UNSPLASH_KEY
        }
        r = requests.get(url, params=params, timeout=10)
        print(f"  Unsplash status: {r.status_code} | keyword: {keyword}")
        if r.status_code == 200:
            data = r.json()
            results = data.get("results", [])
            if results:
                img_url = results[0]["urls"]["regular"]
                print(f"  Image found: {img_url[:60]}...")
                return img_url
            else:
                print(f"  No results for: {keyword}")
        else:
            print(f"  Unsplash error: {r.text[:100]}")
    except Exception as e:
        print(f"  Unsplash exception: {e}")
    return None

def format_caption(entry, source_name):
    title   = entry.get("title", "").strip()
    link    = entry.get("link", "").strip()
    summary = entry.get("summary", "")
    # HTML tag সরাও
    import re
    summary = re.sub(r"<[^>]+>", "", summary)[:250].strip()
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

                title     = entry.get("title", "")
                caption   = format_caption(entry, source_name)

                # Step 1: RSS থেকে image খোঁজো
                image_url = get_rss_image(entry)
                print(f"\n[{source_name}] {title[:40]}...")
                print(f"  RSS image: {image_url or 'none'}")

                # Step 2: না পেলে Unsplash থেকে নাও
                if not image_url:
                    keyword   = extract_english_keyword(title)
                    image_url = get_unsplash_image(keyword)

                try:
                    if image_url:
                        await bot.send_photo(
                            chat_id=CHANNEL_ID,
                            photo=image_url,
                            caption=caption,
                            parse_mode=ParseMode.MARKDOWN
                        )
                        print(f"  ✅ Photo sent!")
                    else:
                        await bot.send_message(
                            chat_id=CHANNEL_ID,
                            text=caption,
                            parse_mode=ParseMode.MARKDOWN,
                            disable_web_page_preview=False
                        )
                        print(f"  ✅ Text sent (no image).")

                    seen.append(uid)
                    new_count += 1
                    await asyncio.sleep(3)

                except Exception as e:
                    print(f"  Send error: {e}")

        except Exception as e:
            print(f"Feed error [{source_name}]: {e}")

    save_seen(seen)
    print(f"\n✅ Done. {new_count} নতুন নিউজ পাঠানো হয়েছে।")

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
