import json
import time

from google import genai
from google.genai import types

from trends import india_trends


def _call(client, model, prompt):
    resp = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    text = resp.text
    data = json.loads(text[text.index("{"): text.rindex("}") + 1])
    for key in ("title", "description", "tags", "scenes"):
        if key not in data:
            raise ValueError(f"Missing key in model output: {key}")
    if len(data["scenes"]) < 3:
        raise ValueError("Too few scenes")
    for s in data["scenes"]:
        for k in ("voice", "caption", "keywords"):
            if not s.get(k):
                raise ValueError(f"Scene missing {k}")
    return data


def generate(cfg, past_titles):
    client = genai.Client()  # GEMINI_API_KEY env se
    cats = cfg["categories"]
    category = cats[len(past_titles) % len(cats)]  # roz agli category
    extra = ""
    if "trending" in category:
        trends = india_trends()
        if trends:
            extra = (f"Trending searches in India right now: {trends}. Pick ONE that is safe and positive "
                     "(no politics, crime, tragedy, adult or celebrity-gossip topics) and make an informative short about it. "
                     "If none is suitable, choose a surprising general-knowledge topic instead.")
        else:
            category = "surprising general-knowledge fact"
    prompt = f"""You write viral YouTube Shorts scripts (30-40 seconds) for Indian viewers. Style: {cfg['channel_style']}.
Today's category: {category}. {extra}
Make exactly {cfg['scenes']} scenes. Scene 1 is a strong hook (a surprising question or claim). The last scene is a punchy ending plus a short "follow for more" line.
Facts must be true and accurate; never invent statistics. Original wording.
Each scene has:
- "voice": narration in natural spoken Hindi, written in Devanagari script (8-16 words).
- "caption": the SAME sentence written in Hinglish (Hindi in Roman letters), same meaning, to show on screen.
- "keywords": 2-3 English words to search a matching vertical stock video (concrete visuals, e.g. "ocean waves", "city night", "person running").
Do NOT repeat these earlier titles: {past_titles[-30:]}.

Reply with ONLY valid JSON:
{{"title": "catchy Hinglish title under 70 chars", "description": "2 lines Hinglish", "tags": ["facts", "shorts"], "scenes": [{{"voice": "...", "caption": "...", "keywords": "..."}}]}}"""

    models = [cfg["model"]] + cfg.get("fallback_models", [])
    last_err = None
    for model in models:
        for attempt in range(1, 3):
            try:
                print(f"Trying {model} (attempt {attempt})")
                return _call(client, model, prompt)
            except Exception as e:
                last_err = e
                print(f"{model} failed: {str(e)[:150]}")
                if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e) or "404" in str(e):
                    break  # quota/model nahi mila: agla model, retry mat karo
                time.sleep(15 * attempt)
    raise last_err
