"""
Everything that touches yt-dlp (downloading) and ffmpeg (cropping).

Two download paths:
  - download_source_video(): full video, forced to .mp4, cached in the
    project folder. Needed for the cropper.
  - download_audio_only(): small audio-only file, used only when
    Whisper fallback transcription is needed. Deleted after use by
    transcript.py.

crop_clip() does the actual cutting/resizing/aspect-ratio/bitrate work
with ffmpeg once a source video exists.
"""

import subprocess
import json as _json

import config
from core.logger import get_logger
from core.project import VideoProject

log = get_logger("downloader")


# ==========================
# DOWNLOADING (yt-dlp)
# ==========================

def download_source_video(project: VideoProject, quality: str = None):
    """
    Downloads the full video, forced into .mp4 for editing-software
    compatibility. Skips the download entirely if source.mp4 already
    exists (cache check).
    """
    if project.has_source_video():
        log.info(f"Source video already cached for {project.title}")
        return project.source_video_path

    from yt_dlp import YoutubeDL

    quality = quality or config.DEFAULT_VIDEO_QUALITY

    options = {
        "quiet": True,
        "format": f"bestvideo[height<={quality}]+bestaudio/best[height<={quality}]",
        "merge_output_format": "mp4",
        "outtmpl": str(project.source_video_path.with_suffix("")) + ".%(ext)s",
        "postprocessors": [{
            "key": "FFmpegVideoConvertor",
            "preferedformat": "mp4",
        }],
    }

    print(f"Downloading source video ({quality}p, forced mp4)...")
    try:
        with YoutubeDL(options) as ydl:
            ydl.download([project.url])
    except Exception as e:
        log.error(f"Source video download failed: {e}")
        raise RuntimeError(f"Could not download video: {e}") from e

    if not project.source_video_path.exists():
        raise RuntimeError(
            "Download finished but source.mp4 wasn't found -- check yt-dlp/ffmpeg install."
        )

    return project.source_video_path


def download_audio_only(project: VideoProject):
    """Small audio-only download, used solely to feed Whisper."""
    from yt_dlp import YoutubeDL

    options = {
        "quiet": True,
        "format": "bestaudio/best",
        "outtmpl": str(project.source_audio_path.with_suffix("")) + ".%(ext)s",
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "m4a",
        }],
    }

    print("No captions available -- downloading audio for local transcription...")
    try:
        with YoutubeDL(options) as ydl:
            ydl.download([project.url])
    except Exception as e:
        log.error(f"Audio download failed: {e}")
        raise RuntimeError(f"Could not download audio: {e}") from e

    if not project.source_audio_path.exists():
        raise RuntimeError("Audio download finished but the expected file wasn't found.")

    return project.source_audio_path


# ==========================
# CROPPING (ffmpeg)
# ==========================

ASPECT_RATIOS = {
    "9:16": (9, 16),
    "1:1": (1, 1),
    "original": None,
}

RESOLUTIONS = {
    "1080p": 1080,
    "720p": 720,
    "original": None,
}


def _probe_dimensions(video_path):
    """Reads width/height with ffprobe."""
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "json", str(video_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    data = _json.loads(result.stdout)
    stream = data["streams"][0]
    return int(stream["width"]), int(stream["height"])


def _build_video_filter(source_path, aspect_ratio: str, resolution: str):
    filters = []

    if aspect_ratio and aspect_ratio != "original" and aspect_ratio in ASPECT_RATIOS:
        target_w_ratio, target_h_ratio = ASPECT_RATIOS[aspect_ratio]
        src_w, src_h = _probe_dimensions(source_path)
        target_ratio = target_w_ratio / target_h_ratio
        src_ratio = src_w / src_h

        if src_ratio > target_ratio:
            # source too wide -- crop the sides
            new_w = int(src_h * target_ratio)
            new_w -= new_w % 2
            filters.append(f"crop={new_w}:{src_h}:(in_w-{new_w})/2:0")
        else:
            # source too tall -- crop top/bottom
            new_h = int(src_w / target_ratio)
            new_h -= new_h % 2
            filters.append(f"crop={src_w}:{new_h}:0:(in_h-{new_h})/2")

    if resolution and resolution != "original" and resolution in RESOLUTIONS:
        height = RESOLUTIONS[resolution]
        filters.append(f"scale=-2:{height}")

    return ",".join(filters) if filters else None


def _calculate_bitrate_kbps(duration_seconds: float, target_size_mb: float, audio_kbps: int = 128) -> int:
    """
    Standard "target file size" bitrate math:
    total_bits = target_size_MB * 8192 (kilobits)
    video_kbps = total_kbps / duration - audio_kbps
    """
    if duration_seconds <= 0:
        return 2000  # sane fallback
    total_kbps_budget = (target_size_mb * 8192) / duration_seconds
    video_kbps = int(total_kbps_budget - audio_kbps)
    return max(video_kbps, 200)  # never go below a watchable floor


def crop_clip(
    source_path,
    output_path,
    start: float,
    end: float,
    aspect_ratio: str = "original",
    resolution: str = "original",
    quality: str = "balanced",
    target_size_mb: float = None,
):
    """
    Cuts [start, end] out of source_path and writes output_path, applying
    aspect ratio crop, resolution scale, and either a quality preset or a
    calculated bitrate to hit a target file size.
    """
    duration = end - start
    video_filter = _build_video_filter(source_path, aspect_ratio, resolution)

    cmd = ["ffmpeg", "-y", "-ss", str(start), "-i", str(source_path), "-t", str(duration)]

    if video_filter:
        cmd += ["-vf", video_filter]

    if target_size_mb:
        video_kbps = _calculate_bitrate_kbps(duration, target_size_mb)
        cmd += ["-b:v", f"{video_kbps}k", "-maxrate", f"{video_kbps}k", "-bufsize", f"{video_kbps * 2}k"]
    else:
        crf = {"high": "18", "balanced": "23", "small": "28"}.get(quality, "23")
        cmd += ["-crf", crf, "-preset", "veryfast"]

    cmd += ["-c:a", "aac", "-b:a", "128k", str(output_path)]

    log.info(f"Running ffmpeg crop: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0 or not output_path.exists():
        log.error(f"ffmpeg crop failed: {result.stderr[-1000:]}")
        raise RuntimeError(f"ffmpeg failed to crop the clip. See logs/whop.log for details.")

    return output_path
