import os
import requests
import feedparser
from bs4 import BeautifulSoup

# --- تنظیمات ربات و کانال علم و فناوری ---
BOT_TOKEN = "bot166621:f3210f93-57a6-4692-97bc-e13fb48269fb"
EITAA_CHANNEL_ID = "TechScience_News"  # آیدی کانال شما
HISTORY_FILE = "sent_tech.txt"

# منابع خبری علم و فناوری (سایت‌های معتبر و کانال‌های تلگرام)
SOURCES = [
    {"type": "rss", "url": "https://www.zoomit.ir/feed/"},
    {"type": "rss", "url": "https://digiato.com/feed"},
    {"type": "telegram", "channel": "digiato"},
    {"type": "telegram", "channel": "zoomit"},
]

def load_sent_ids():
    """بارگذاری شناسه‌های ارسال‌شده قبلی"""
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return set(line.strip() for line in f if line.strip())
    return set()

def save_sent_id(item_id):
    """ذخیره شناسه خبر ارسال شده"""
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(f"{item_id}\n")

def clean_summary_text(html_text, max_sentences=3):
    """پاک‌سازی تگ‌های HTML و خلاصه کردن به ۲ یا ۳ جمله"""
    if not html_text:
        return ""
    soup = BeautifulSoup(html_text, "html.parser")
    text = soup.get_text(separator=" ").strip()
    sentences = [s.strip() for s in text.split(".") if s.strip()]
    if sentences:
        short_text = ". ".join(sentences[:max_sentences]) + "."
        return short_text
    return text[:250] + "..."

def send_to_eitaa(title, summary, image_url=None):
    """ارسال به ایتا با تیتر کاملاً بولد و بدون ستاره‌های اضافه"""
    clean_title = title.replace('*', '').strip()
    caption = f"**{clean_title}**\n\n{summary}\n\n🆔 @{EITAA_CHANNEL_ID}"

    # ۱. ارسال همراه با تصویر در صورت وجود
    if image_url:
        try:
            img_resp = requests.get(image_url, timeout=10)
            if img_resp.status_code == 200:
                files = {'file': ('image.jpg', img_resp.content, 'image/jpeg')}
                data = {'caption': caption}
                url = f"https://eitaayar.ir/api/{BOT_TOKEN}/sendFile"
                res = requests.post(url, data=data, files=files, timeout=15)
                if res.status_code == 200:
                    return True
        except Exception as e:
            print(f"Error sending image: {e}")

    # ۲. ارسال متن ساده در صورت نبود عکس یا بروز خطا
    url = f"https://eitaayar.ir/api/{BOT_TOKEN}/sendMessage"
    payload = {
        'chat_id': EITAA_CHANNEL_ID,
        'text': caption
    }
    res = requests.post(url, json=payload, timeout=15)
    return res.status_code == 200

def process_rss(url, sent_ids):
    feed = feedparser.parse(url)
    for entry in feed.entries[:5]:  # ۵ خبر آخر
        item_id = entry.get("id", entry.get("link"))
        if item_id in sent_ids:
            continue

        title = entry.get("title", "")
        summary = clean_summary_text(entry.get("summary", ""))
        
        # استخراج عکس
        image_url = None
        if "media_content" in entry and len(entry.media_content) > 0:
            image_url = entry.media_content[0].get("url")
        elif "enclosures" in entry and len(entry.enclosures) > 0:
            image_url = entry.enclosures[0].get("url")

        if send_to_eitaa(title, summary, image_url):
            print(f"[Tech RSS Sent]: {title}")
            save_sent_id(item_id)
            sent_ids.add(item_id)

def process_telegram(channel_name, sent_ids):
    url = f"https://t.me/s/{channel_name}"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        if resp.status_code != 200:
            return
        
        soup = BeautifulSoup(resp.text, "html.parser")
        messages = soup.find_all("div", class_="tgme_widget_message_wrap")
        
        for msg in messages[-5:]:
            msg_tag = msg.find("div", class_="tgme_widget_message")
            if not msg_tag:
                continue
            msg_id = msg_tag.get("data-post")
            if not msg_id or msg_id in sent_ids:
                continue

            text_tag = msg.find("div", class_="tgme_widget_message_text")
            if not text_tag:
                continue
            
            full_text = text_tag.get_text("\n").strip()
            lines = [line.strip() for line in full_text.split("\n") if line.strip()]
            if not lines:
                continue

            title = lines[0]
            summary = "\n".join(lines[1:3]) if len(lines) > 1 else ""

            image_url = None
            photo_tag = msg.find("a", class_="tgme_widget_message_photo_wrap")
            if photo_tag and "style" in photo_tag.attrs:
                style = photo_tag["style"]
                if "background-image:url('" in style:
                    image_url = style.split("background-image:url('")[1].split("')")[0]

            if send_to_eitaa(title, summary, image_url):
                print(f"[Tech TG Sent]: {title}")
                save_sent_id(msg_id)
                sent_ids.add(msg_id)
    except Exception as e:
        print(f"Error fetching telegram {channel_name}: {e}")

def main():
    sent_ids = load_sent_ids()
    for src in SOURCES:
        if src["type"] == "rss":
            process_rss(src["url"], sent_ids)
        elif src["type"] == "telegram":
            process_telegram(src["channel"], sent_ids)

if __name__ == "__main__":
    main()
