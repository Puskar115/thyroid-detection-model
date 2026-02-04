import requests
import random
from datetime import datetime
import joblib
import os

BASE_LOC = (23.4123, 85.4399)  # Mesra

REDDIT_SOURCES = [
    "https://www.reddit.com/r/news/search.json?q=flood&sort=new&limit=5"]


def generate_random_location():
    return BASE_LOC[0] + random.uniform(-0.03, 0.03), BASE_LOC[1] + random.uniform(-0.03, 0.03)


def classify_text_simple(text):
    text = text.lower()
    if "trapped" in text or "die" in text:
        return "CRITICAL", "Search and Rescue"
    if "help" in text or "food" in text:
        return "HIGH", "Medical/Supplies"
    return "MEDIUM", "General"


def scrape_reddit():
    scraped_data = []
    headers = {'User-Agent': 'Mozilla/5.0'}
    for url in REDDIT_SOURCES:
        try:
            response = requests.get(url, headers=headers, timeout=3)
            if response.status_code != 200:
                continue
            posts = response.json().get('data', {}).get('children', [])
            for post in posts:
                p = post['data']
                urgency, category = classify_text_simple(p.get('title', ''))
                media = p.get('url_overridden_by_dest') if 'url_overridden_by_dest' in p and p['url_overridden_by_dest'].endswith(
                    ('.jpg', '.png')) else None

                scraped_data.append({
                    "platform": "Reddit", "user": f"u/{p.get('author', 'anon')}",
                    "message": p.get('title', '')[:150],
                    "lat": generate_random_location()[0], "lon": generate_random_location()[1],
                    "urgency": urgency, "category": category,
                    "media_url": media, "timestamp": datetime.now().strftime("%H:%M:%S"),
                    "source": "Social Media"
                })
        except:
            pass
    return scraped_data


def generate_synthetic_data():
    templates = [
        ("Twitter", "@local_news", "BREAKING: Bridge collapsed near river. People trapped.",
         "CRITICAL", "Search and Rescue"),
        ("Instagram", "@live_updates",
         "Photo: Shelter overflowing. Need food.", "HIGH", "Medical/Supplies"),
        ("Facebook", "Community", "My brother is stuck on the roof.",
         "CRITICAL", "Search and Rescue")
    ]
    results = []
    for platform, user, msg, urg, cat in random.sample(templates, 3):
        lat, lon = generate_random_location()
        results.append({
            "platform": platform, "user": user, "message": msg,
            "lat": lat, "lon": lon, "urgency": urg, "category": cat,
            "media_url": None, "timestamp": datetime.now().strftime("%H:%M:%S"),
            "source": "Social Media"
        })
    return results


def run_scraper_pipeline():
    return scrape_reddit() + generate_synthetic_data()