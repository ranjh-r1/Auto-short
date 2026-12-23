import os
import random
import time

import requests

API = "https://pixabay.com/api/videos/"


def _search(query, key):
    r = requests.get(API, timeout=30, params={
        "key": key, "q": query[:90], "per_page": 20,
        "safesearch": "true", "min_width": 1280})
    r.raise_for_status()
    return r.json().get("hits", [])


def _best(hit):
    vids = hit.get("videos", {})
    v = vids.get("large") or vids.get("medium")
    return v if v and v.get("url") else None


def fetch_clip(query, path, used):
    """Pixabay se stock video download karo. Success pe True, warna False (gradient background chalega)."""
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        print("PIXABAY_API_KEY set nahi hai, gradient background use hoga")
        return False
        if isinstance(query, list): query = "".join(str(x) for x in query)
    words = query.split()
    for q in (query, " ".join(words[:2]), words[0] if words else "nature", "nature"):
        for attempt in (1, 2):
            try:
                hits = [h for h in _search(q, key) if h["id"] not in used and _best(h)]
                random.shuffle(hits)
                hits.sort(key=lambda h: _best(h)["width"] >= _best(h)["height"])  # vertical pehle
                if not hits:
                    break
                h = hits[0]
                with requests.get(_best(h)["url"], stream=True, timeout=120) as resp:
                    resp.raise_for_status()
                    with open(path, "wb") as out:
                        for chunk in resp.iter_content(1 << 20):
                            out.write(chunk)
                used.add(h["id"])
                return True
            except Exception as e:
                print(f"pixabay '{q}' attempt {attempt} failed:", str(e)[:120])
                time.sleep(5)
    return False
