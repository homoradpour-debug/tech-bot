import os
import re
import html
import requests
import feedparser

BOT_TOKEN = os.environ.get('EITAYAR_TOKEN')
CHAT_ID = "TechScience_News"  # آیدی کانال علم و فناوری بدون @

# لیست فیدهای اختصاصی فناوری، علم و تکنولوژی
RSS_FEEDS = [
    "https://www.zoomit.ir/feed/",
    "https://digiato.com/feed",
    "https://www.isna.ir/rss/tp/11",       # ایسنا - علمی و دانشگاهی
    "https://www.isna.ir/rss/tp/24",       # ایسنا - فناوری اطلاعات و ارتباطات
    "https://www.mehrnews.com/rss/tp/9",   # مهر - دانش و فناوری
    "https://fararu.com/fa/rss/allnews"    # فرارو با فیلتر کلیدواژه
]

# کلیدواژه‌های تضمین فناوری و علمی
TECH_KEYWORDS = [
    'هوش مصنوعی', 'گوشی', 'موبایل', 'سامسونگ', 'اپل', 'آیفون', 'شیائومی', 
    'فناوری', 'تکنولوژی', 'ناسا', 'فضا', 'هوافضا', 'ماهواره', 'اینترنت',
    'کامپیوتر', 'لپ‌تاپ', 'پردازنده', 'تراشه', 'گوگل', 'مایکروسافت',
    'سیارک', 'سیاره', 'دانشمندان', 'کشف', 'ربات', 'علمی', 'پزشکی',
    'اندروید', 'ویندوز', 'هک', 'امنیت سایبری', 'نجوم', 'کهکشان'
]

SENT_FILE = "sent_links.txt"

def clean_html(raw_html):
    if not raw_html:
        return ""
    text = re.sub(r'<[^>]+>', '', raw_html)
    return html.unescape(text).strip()

def send_to_eitaa(text):
    if not BOT_TOKEN:
        print("خطا: توکن ایتایار تنظیم نشده است!")
        return False
    url = f"https://eitaayar.ir/api/{BOT_TOKEN}/sendMessage"
    data = {
        'chat_id': CHAT_ID,
        'text': text
    }
    try:
        res = requests.post(url, data=data, timeout=15)
        res_json = res.json()
        print("پاسخ سرور ایتا:", res_json)
        return res_json.get('ok', False)
    except Exception as e:
        print("خطا در ارسال به ایتا:", e)
        return False

def main():
    if os.path.exists(SENT_FILE):
        with open(SENT_FILE, "r", encoding="utf-8") as f:
            sent_links = set(line.strip() for line in f if line.strip())
    else:
        sent_links = set()

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }

    new_sent = []
    print("در حال بررسی اخبار فناوری و علمی...")

    for feed_url in RSS_FEEDS:
        try:
            resp = requests.get(feed_url, headers=headers, timeout=12)
            feed = feedparser.parse(resp.content)
            
            for entry in feed.entries[:8]:
                link = entry.get('link', '').strip()
                if not link or link in sent_links:
                    continue

                title = clean_html(entry.get('title', ''))
                summary = clean_html(entry.get('summary', ''))

                # برش خلاصه متن
                if len(summary) > 200:
                    summary = summary[:200] + "..."

                content_to_check = f"{title} {summary}"

                # فیلتر فیدهای عمومی
                if "fararu.com" in feed_url:
                    if not any(k in content_to_check for k in TECH_KEYWORDS):
                        continue

                # ساخت متن پیام
                msg = f"💡 **{title}**\n\n{summary}\n\n🌐 کانال علم و فناوری روز:\n🆔 @{CHAT_ID}"

                print(f"ارسال خبر: {title}")
                if send_to_eitaa(msg):
                    sent_links.add(link)
                    new_sent.append(link)
                
                # برای جلوگیری از اسپم، هر بار حداکثر ۳ خبر ارسال شود
                if len(new_sent) >= 3:
                    break

        except Exception as e:
            print(f"خطا در دریافت فید {feed_url}: {e}")

        if len(new_sent) >= 3:
            break

    if new_sent:
        with open(SENT_FILE, "a", encoding="utf-8") as f:
            for l in new_sent:
                f.write(l + "\n")
        print(f"مجموعاً {len(new_sent)} خبر با موفقیت ارسال شد.")
    else:
        print("خبر جدیدی پیدا نشد.")

if __name__ == "__main__":
    main()
