"""YouTube upload and management service."""

import os
import json
from typing import Optional
from config.settings import settings

# Token storage path
TOKEN_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "config", "youtube_token.json")


def get_youtube_client():
    """Build and return an authenticated YouTube API client."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    if not os.path.exists(TOKEN_PATH):
        raise RuntimeError("YouTube not authenticated. Please connect your YouTube account first.")

    with open(TOKEN_PATH) as f:
        token_data = json.load(f)

    credentials = Credentials(
        token=token_data["access_token"],
        refresh_token=token_data.get("refresh_token"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.YOUTUBE_CLIENT_ID,
        client_secret=settings.YOUTUBE_CLIENT_SECRET,
    )

    return build("youtube", "v3", credentials=credentials)


def get_auth_url() -> str:
    """Generate YouTube OAuth2 authorization URL."""
    from google_auth_oauthlib.flow import Flow

    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": settings.YOUTUBE_CLIENT_ID,
                "client_secret": settings.YOUTUBE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.YOUTUBE_REDIRECT_URI],
            }
        },
        scopes=["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"],
    )
    flow.redirect_uri = settings.YOUTUBE_REDIRECT_URI

    auth_url, _ = flow.authorization_url(prompt="consent", access_type="offline")
    return auth_url


def handle_oauth_callback(code: str) -> dict:
    """Handle OAuth2 callback and save tokens."""
    from google_auth_oauthlib.flow import Flow

    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": settings.YOUTUBE_CLIENT_ID,
                "client_secret": settings.YOUTUBE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.YOUTUBE_REDIRECT_URI],
            }
        },
        scopes=["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"],
    )
    flow.redirect_uri = settings.YOUTUBE_REDIRECT_URI
    flow.fetch_token(code=code)

    credentials = flow.credentials
    token_data = {
        "access_token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_uri": credentials.token_uri,
        "client_id": credentials.client_id,
        "client_secret": credentials.client_secret,
    }

    os.makedirs(os.path.dirname(TOKEN_PATH), exist_ok=True)
    with open(TOKEN_PATH, "w") as f:
        json.dump(token_data, f)

    return {"status": "connected", "message": "YouTube account connected successfully"}


async def upload_video(
    video_path: str,
    title: str,
    description: str = "",
    tags: Optional[list[str]] = None,
    privacy_status: str = "private",
) -> dict:
    """Upload a video to YouTube as a Short."""
    from googleapiclient.http import MediaFileUpload

    youtube = get_youtube_client()

    body = {
        "snippet": {
            "title": title,
            "description": description + "\n\n#Shorts",
            "tags": tags or [],
            "categoryId": "22",  # People & Blogs
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")

    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = request.execute()

    return {
        "video_id": response["id"],
        "url": f"https://youtube.com/shorts/{response['id']}",
        "status": response["status"]["uploadStatus"],
    }


def is_authenticated() -> bool:
    """Check if YouTube account is connected."""
    return os.path.exists(TOKEN_PATH)
