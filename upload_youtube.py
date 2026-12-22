import os

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


def upload(video_path, meta, privacy="private", made_for_kids=False):
    creds = Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    youtube = build("youtube", "v3", credentials=creds)
    title = meta["title"][:90]
    if "#Shorts" not in title:
        title += " #Shorts"
    body = {
        "snippet": {
            "title": title[:100],
            "description": meta["description"] + "\n\n#Shorts #kids",
            "tags": meta["tags"][:15],
            "categoryId": "27" if not made_for_kids else "24",
        },
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": bool(made_for_kids)},
    }
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()
    return response["id"]
