from yt_dlp import YoutubeDL

def save_metadata(project):
    pass

def fetch_metadata(url):
    options = {
        "quiet": True,
        "skip_download": True,
    }

    with YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=False)

    return {
        "title": info["title"],
        "uploader": info["uploader"],
        "duration": info["duration"],
        "video_id": info["id"],
        "url": info["webpage_url"],
    }