import xml.etree.ElementTree as ET

import requests


def india_trends(limit=10):
    """Google Trends ki public RSS se aaj ke India trends. Fail ho to khali list (bot phir bhi chalega)."""
    try:
        r = requests.get("https://trends.google.com/trending/rss?geo=IN", timeout=15,
                         headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        root = ET.fromstring(r.content)
        titles = [i.findtext("title") for i in root.iter("item")]
        return [t for t in titles if t][:limit]
    except Exception as e:
        print("trends fetch failed:", str(e)[:100])
        return []
