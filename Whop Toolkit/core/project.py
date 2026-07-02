from pathlib import Path
import json
from datetime import datetime

import config


class VideoProject:
    """
    Represents a single YouTube video project.

    Every downloaded transcript, clip, report, and log
    belongs to one VideoProject. One folder per video, under
    projects/<safe title>/.
    """

    def __init__(self, title, url, video_id, duration, uploader):
        self.title = title
        self.url = url
        self.video_id = video_id
        self.duration = duration
        self.uploader = uploader

        safe_title = "".join(c for c in title if c not in r'\/:*?"<>|').strip()

        self.project_folder = config.PROJECTS_FOLDER / safe_title
        # alias kept for backwards compatibility with older module code
        self.project_path = self.project_folder

        self.clips_folder = self.project_folder / "clips"
        self.reports_folder = self.project_folder / "reports"
        self.transcripts_folder = self.project_folder / "transcripts"

        # Well-known file paths inside the project
        self.info_path = self.project_folder / "info.json"
        self.transcript_json_path = self.transcripts_folder / "transcript.json"
        self.transcript_txt_path = self.transcripts_folder / "transcript.txt"
        self.transcript_srt_path = self.transcripts_folder / "transcript.srt"
        self.scenes_json_path = self.project_folder / "scenes.json"
        self.scenes_txt_path = self.project_folder / "scenes.txt"
        self.source_video_path = self.project_folder / f"source.{config.PREFERRED_FORMAT}"
        self.source_audio_path = self.project_folder / "audio.m4a"

    def create(self):
        """Creates the project folders (safe to call every run)."""
        self.project_folder.mkdir(parents=True, exist_ok=True)
        self.clips_folder.mkdir(exist_ok=True)
        self.reports_folder.mkdir(exist_ok=True)
        self.transcripts_folder.mkdir(exist_ok=True)

    def save_info(self):
        """Saves project information into info.json"""
        info = {
            "title": self.title,
            "url": self.url,
            "video_id": self.video_id,
            "duration": self.duration,
            "uploader": self.uploader,
            "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        with open(self.info_path, "w", encoding="utf-8") as f:
            json.dump(info, f, indent=4, ensure_ascii=False)

    @staticmethod
    def load(folder_name: str) -> "VideoProject":
        """
        Rebuilds a VideoProject from an existing projects/<folder_name>/info.json.
        Used by the CLI when the user picks an already-downloaded video
        instead of pasting a new URL.
        """
        folder = config.PROJECTS_FOLDER / folder_name
        info_path = folder / "info.json"
        with open(info_path, "r", encoding="utf-8") as f:
            info = json.load(f)

        project = VideoProject(
            title=info["title"],
            url=info["url"],
            video_id=info["video_id"],
            duration=info["duration"],
            uploader=info["uploader"],
        )
        project.create()
        return project

    @staticmethod
    def list_all() -> list:
        """Returns folder names of every existing project, newest first."""
        if not config.PROJECTS_FOLDER.exists():
            return []
        folders = [
            p for p in config.PROJECTS_FOLDER.iterdir()
            if p.is_dir() and (p / "info.json").exists()
        ]
        folders.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return [p.name for p in folders]

    def has_transcript(self) -> bool:
        return self.transcript_json_path.exists()

    def has_scenes(self) -> bool:
        return self.scenes_json_path.exists()

    def has_source_video(self) -> bool:
        return self.source_video_path.exists()

    def __str__(self):
        return f"{self.title} ({self.video_id})"
