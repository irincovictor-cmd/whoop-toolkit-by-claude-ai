"""
Whop Toolkit -- CLI entry point.

    python whop.py

No GUI, no database. Everything lives under projects/<video title>/.
See docs/USER_GUIDE.md for setup and docs/DEVELOPER_GUIDE.md for
how the pieces fit together.
"""

import sys

import config
from core.project import VideoProject
from core.logger import get_logger
from core import activity_log, settings as settings_module

from modules import metadata, transcript, analyzer, scorer, exporter, downloader, storage_manager
from modules.utils import ask_choice, ask_yes_no
from modules import clip_selector

log = get_logger("main")


# ==========================
# PROJECT SELECTION
# ==========================

def get_or_create_project() -> VideoProject:
    """
    Main way in: ask for a YouTube URL, reuse the project if this
    video's already been fetched before, otherwise create it fresh.
    """
    url = input("\nPaste a YouTube URL: ").strip()
    if not url:
        return None

    print("Fetching video info...")
    try:
        info = metadata.fetch_metadata(url)
    except Exception as e:
        print(f"Couldn't fetch that video: {e}")
        return None

    project = VideoProject(
        title=info["title"],
        url=info["url"],
        video_id=info["video_id"],
        duration=info["duration"],
        uploader=info["uploader"],
    )

    is_new = not project.project_folder.exists()
    project.create()
    project.save_info()

    print(f"{'Created new' if is_new else 'Loaded existing'} project: {project.title}")
    return project


def pick_existing_project() -> VideoProject:
    """Used by Scene Detection / Cropper / Storage Manager to reuse an already-fetched video."""
    names = VideoProject.list_all()
    if not names:
        print("\nNo projects yet -- fetch a video first (Menu Option 1).")
        return None

    choice = ask_choice("\nWhich video?", names)
    return VideoProject.load(choice)


# ==========================
# MENU 1: TRANSCRIPT
# ==========================

def menu_transcript():
    project = get_or_create_project()
    if not project:
        return

    if project.has_transcript() and not ask_yes_no("Transcript already exists -- re-run anyway?", default=False):
        print("Using cached transcript.")
        activity_log.log_activity("Viewed cached transcript", project.title)
        return

    model_size = clip_selector.prompt_whisper_model()

    try:
        transcript.get_transcript(project, model_size=model_size, force=True)
    except RuntimeError as e:
        print(f"\nTranscription failed: {e}")
        return

    print(f"\nSaved transcript to: {project.transcripts_folder}")
    print("  - transcript.txt")
    print("  - transcript.srt")
    activity_log.log_activity("Generated transcript", project.title)


# ==========================
# MENU 2: TOP 5 SCENE DETECTION
# ==========================

def menu_scene_detection():
    project = pick_existing_project()
    if not project:
        return

    if not project.has_transcript():
        print("This video has no transcript yet -- run Menu Option 1 first.")
        return

    t = transcript.load_transcript(project)
    candidates = analyzer.find_candidate_scenes(t)

    if not candidates:
        print("Couldn't find any candidate scenes -- video may be too short.")
        return

    top_scenes = scorer.score_candidates(candidates)
    exporter.save_scenes(project, top_scenes)

    print("\n" + exporter.format_scenes_block(top_scenes))
    print(f"Saved to: {project.scenes_txt_path}")
    print("Copy the block above into your favorite AI for further editing ideas if you like.")

    activity_log.log_activity("Found Top 5 scenes", project.title)


# ==========================
# MENU 3: VIDEO CROPPER
# ==========================

def menu_cropper():
    project = pick_existing_project()
    if not project:
        return

    mode = clip_selector.prompt_crop_mode()

    if mode == "cached":
        scenes = exporter.load_scenes(project)
        if not scenes:
            print("No cached scenes for this video yet -- run Menu Option 2 first, or use Manual mode.")
            return
        idx = clip_selector.prompt_scene_number(len(scenes))
        chosen = scenes[idx]
        start, end = chosen.start, chosen.end
        label = f"scene_{idx + 1}"
    else:
        start, end = clip_selector.prompt_manual_timestamps()
        label = f"manual_{int(start)}s"

    settings = clip_selector.prompt_export_settings()

    try:
        downloader.download_source_video(project)
    except RuntimeError as e:
        print(f"\n{e}")
        return

    output_path = project.clips_folder / f"{label}.mp4"

    print("\nCropping clip...")
    try:
        downloader.crop_clip(
            source_path=project.source_video_path,
            output_path=output_path,
            start=start,
            end=end,
            **settings,
        )
    except RuntimeError as e:
        print(f"\n{e}")
        return

    print(f"Saved clip: {output_path}")

    if project.has_transcript():
        t = transcript.load_transcript(project)
        txt_path, srt_path = exporter.export_clip_transcript(project, t, start, end, output_path)
        print(f"Saved matching transcript: {txt_path.name}, {srt_path.name}")

    if mode == "manual" and clip_selector.prompt_save_manual_to_cache():
        from core.candidate import CandidateClip
        exporter.add_scene(project, CandidateClip(start=start, end=end, text="(manual clip)"))
        print("Saved to scene cache for next time.")

    storage_manager.maybe_auto_clean(project)
    activity_log.log_activity(f"Cropped clip ({label})", project.title)


# ==========================
# MENU 4: STORAGE MANAGER
# ==========================

def menu_storage_manager():
    choice = ask_choice(
        "\nStorage Manager:",
        [
            f"Toggle Auto-Clean (currently {'ON' if storage_manager.is_auto_clean_enabled() else 'OFF'})",
            "Clear Video Cache (delete source videos, keep transcripts/clips)",
            "Deep Clean (delete an entire project)",
        ],
    )

    if choice.startswith("Toggle"):
        new_state = storage_manager.toggle_auto_clean()
        print(f"Auto-Clean is now {'ON' if new_state else 'OFF'}.")
        activity_log.log_activity(f"Set Auto-Clean {'ON' if new_state else 'OFF'}")

    elif choice.startswith("Clear"):
        cleaned = storage_manager.clear_video_cache()
        if not cleaned:
            print("No source videos to clear -- already clean.")
        else:
            total = sum(size for _, size in cleaned)
            for title, size in cleaned:
                print(f"  - {title}: {size} MB freed")
            print(f"Total freed: {round(total, 1)} MB")
        activity_log.log_activity("Cleared video cache")

    elif choice.startswith("Deep"):
        names = VideoProject.list_all()
        if not names:
            print("No projects to delete.")
            return
        target = ask_choice("Delete which project? This cannot be undone.", names)
        if ask_yes_no(f"Really delete '{target}' and everything in it?", default=False):
            storage_manager.deep_clean(target)
            print(f"Deleted '{target}'.")
            activity_log.log_activity(f"Deep cleaned project '{target}'")
        else:
            print("Cancelled.")


# ==========================
# MAIN LOOP
# ==========================

def main():
    activity_log.print_welcome_message()

    while True:
        choice = ask_choice(
            "\n=== Whop Toolkit ===",
            [
                "Transcript (fetch/generate captions for a video)",
                "Top 5 Best Scene Detection",
                "Video Cropper",
                "Storage Manager",
                "Exit",
            ],
        )

        if choice.startswith("Transcript"):
            menu_transcript()
        elif choice.startswith("Top 5"):
            menu_scene_detection()
        elif choice.startswith("Video Cropper"):
            menu_cropper()
        elif choice.startswith("Storage"):
            menu_storage_manager()
        elif choice.startswith("Exit"):
            print("See you next time.")
            sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted -- see you next time.")
        sys.exit(0)
    except Exception as e:
        log.exception("Unhandled error in main loop")
        print(f"\nSomething went wrong: {e}")
        print("Details were saved to logs/whop.log")
        sys.exit(1)
