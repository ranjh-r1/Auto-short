import json
import os
import sys
import time
import traceback
from datetime import datetime, timezone

from googleapiclient.errors import HttpError

from generate_script import generate
from make_video import build_video
from upload_youtube import upload

HISTORY = "history.json"


def load_history():
    if os.path.exists(HISTORY):
        with open(HISTORY) as f:
            return json.load(f)
    return []


def save_history(h):
    with open(HISTORY, "w") as f:
        json.dump(h, f, indent=2, ensure_ascii=False)


def retry(label, fn, tries, wait, fatal=()):
    """fn ko tries baar chalao. fatal exceptions pe turant ruk jao."""
    for attempt in range(1, tries + 1):
        try:
            return fn()
        except fatal:
            raise
        except Exception:
            print(f"[{label}] attempt {attempt}/{tries} failed:")
            traceback.print_exc()
            if attempt == tries:
                raise
            time.sleep(wait * attempt)


def main():
    with open("config.json") as f:
        cfg = json.load(f)
    history = load_history()
    dry = os.environ.get("DRY_RUN") == "1"
    titles = [h["title"] for h in history]

    try:
        # 1) Script sirf EK baar banti hai (Gemini quota bachane ke liye)
        meta = generate(cfg, titles)
        # 2) Video: 2 koshish
        video = retry("video", lambda: build_video(meta["scenes"], cfg), 2, 20)
        if dry:
            print("DRY RUN ok:", meta["title"], "->", video)
            return 0
        # 3) Upload: 3 koshish, lekin permission/channel error pe turant ruko
        def up():
            try:
                return upload(video, meta, cfg["privacy"], cfg.get("made_for_kids", False))
            except HttpError as e:
                if e.resp.status in (400, 401, 403):
                    print("YouTube ne mana kiya (channel/permission/token check karo):", e)
                    raise SystemExit(1)
                raise
        video_id = retry("upload", up, 3, 30)
    except Exception:
        traceback.print_exc()
        return 1

    history.append({"title": meta["title"], "id": video_id,
                    "date": datetime.now(timezone.utc).isoformat()})
    save_history(history)
    print("Uploaded:", f"https://youtube.com/shorts/{video_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
