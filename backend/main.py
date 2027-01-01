from pathlib import Path
from urllib.parse import urlparse
import os
import re
import tempfile
import shutil

import yt_dlp
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, HttpUrl, Field
from starlette.background import BackgroundTask

app = FastAPI(title="StreamFetch API", version="1.0.0")

origins = os.getenv("FRONTEND_ORIGIN", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

ALLOWED_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"}


class VideoRequest(BaseModel):
    url: HttpUrl
    quality: int = Field(default=720, ge=144, le=2160)


def validate_youtube_url(raw_url: str) -> str:
    parsed = urlparse(raw_url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"http", "https"} or host not in ALLOWED_HOSTS:
        raise HTTPException(status_code=400, detail="Please provide a valid YouTube video URL.")
    if parsed.username or parsed.password:
        raise HTTPException(status_code=400, detail="Credentials in URLs are not allowed.")
    return raw_url


def ydl_options():
    return {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 20,
        "retries": 2,
    }


@app.get("/")
def root():
    return {"name": "StreamFetch API", "docs": "/docs", "status": "running"}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/info")
def video_info(request: VideoRequest):
    url = validate_youtube_url(str(request.url))
    try:
        with yt_dlp.YoutubeDL(ydl_options()) as ydl:
            info = ydl.extract_info(url, download=False)
        return {
            "id": info.get("id"),
            "title": info.get("title") or "Untitled video",
            "uploader": info.get("uploader") or "Unknown creator",
            "duration": info.get("duration"),
            "thumbnail": info.get("thumbnail"),
            "webpage_url": info.get("webpage_url"),
        }
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not read video information: {str(exc)[:240]}")


@app.post("/api/download")
def download_video(request: VideoRequest):
    url = validate_youtube_url(str(request.url))
    temp_dir = Path(tempfile.mkdtemp(prefix="streamfetch_"))
    output_template = str(temp_dir / "%(title).100s.%(ext)s")
    quality = request.quality

    options = {
        **ydl_options(),
        "format": f"best[height<={quality}]/best",
        "format_sort": [f"res:{quality}"],
        "outtmpl": output_template,
        "merge_output_format": "mp4",
    }

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            prepared = Path(ydl.prepare_filename(info))
            candidates = [prepared, prepared.with_suffix(".mp4")]
            output_file = next((p for p in candidates if p.exists()), None)
            if output_file is None:
                matches = list(temp_dir.glob("*"))
                output_file = matches[0] if matches else None

        if output_file is None or not output_file.is_file():
            shutil.rmtree(temp_dir, ignore_errors=True)
            raise HTTPException(status_code=500, detail="The downloaded file could not be found.")

        safe_name = re.sub(r'[\\/:*?"<>|]+', "_", info.get("title") or "video").strip(" .")
        filename = f"{safe_name or 'video'}{output_file.suffix}"
        return FileResponse(
            path=str(output_file),
            filename=filename,
            media_type="application/octet-stream",
            background=BackgroundTask(shutil.rmtree, temp_dir, ignore_errors=True),
        )
    except HTTPException:
        raise
    except Exception as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=422, detail=f"Download failed: {str(exc)[:240]}")
