"""
CLI interaction for the Video Cropper (Menu Option 3).

This module ONLY gathers input from the user via prompts. It never
touches ffmpeg, yt-dlp, or the filesystem beyond reading what
exporter.py already saved.
"""

from modules.utils import ask_choice, ask_yes_no, timestamp_to_seconds
from modules.downloader import ASPECT_RATIOS, RESOLUTIONS


def prompt_crop_mode() -> str:
    return ask_choice(
        "\nHow do you want to crop this video?",
        ["Cached scene (pick from Top 5)", "Manual timestamps"],
    ).split(" ")[0].lower()  # "cached" or "manual"


def prompt_scene_number(max_scenes: int) -> int:
    while True:
        raw = input(f"Which scene number (1-{max_scenes})? > ").strip()
        try:
            n = int(raw)
            if 1 <= n <= max_scenes:
                return n - 1  # zero-indexed
        except ValueError:
            pass
        print(f"Enter a number between 1 and {max_scenes}.")


def prompt_manual_timestamps():
    """Accepts either HH:MM:SS or raw seconds."""
    def parse(raw: str) -> float:
        raw = raw.strip()
        if ":" in raw:
            return float(timestamp_to_seconds(raw))
        return float(raw)

    while True:
        try:
            start_raw = input("Start timestamp (HH:MM:SS or seconds): ").strip()
            end_raw = input("End timestamp (HH:MM:SS or seconds): ").strip()
            start = parse(start_raw)
            end = parse(end_raw)
            if end > start:
                return start, end
            print("End must be after start.")
        except ValueError:
            print("Couldn't parse that -- use HH:MM:SS or plain seconds.")


def prompt_export_settings():
    aspect_ratio = ask_choice(
        "\nAspect ratio:",
        list(ASPECT_RATIOS.keys()),
        default_index=list(ASPECT_RATIOS.keys()).index("original"),
    )
    resolution = ask_choice(
        "\nResolution:",
        list(RESOLUTIONS.keys()),
        default_index=list(RESOLUTIONS.keys()).index("original"),
    )
    quality = ask_choice(
        "\nQuality preset:",
        ["high", "balanced", "small"],
        default_index=1,
    )

    target_size_mb = None
    if ask_yes_no("\nSet a target file size limit (e.g. for a 50MB upload cap)?", default=False):
        while True:
            raw = input("Target size in MB: ").strip()
            try:
                target_size_mb = float(raw)
                break
            except ValueError:
                print("Enter a number, e.g. 50")

    return {
        "aspect_ratio": aspect_ratio,
        "resolution": resolution,
        "quality": quality,
        "target_size_mb": target_size_mb,
    }


def prompt_save_manual_to_cache() -> bool:
    return ask_yes_no("Save this clip's timestamps to the scene cache for next time?", default=True)


def prompt_whisper_model() -> str:
    return ask_choice(
        "\nWhisper model (only used if this video has no YouTube captions):",
        ["base (fast)", "small (balanced)", "medium (high accuracy)"],
        default_index=0,
    ).split(" ")[0]
