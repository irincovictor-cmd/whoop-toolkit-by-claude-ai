# Changelog

## v0.4

Added
- Whisper fallback transcription (faster-whisper, base/small/medium)
- SRT subtitle export alongside plain-text transcripts
- Hallucination filtering for repeated Whisper output
- Top 5 scene detection (offline heuristic scorer, no API cost)
- scenes.json / scenes.txt caching per project
- Video cropper: cached-scene mode and manual-timestamp mode
- Aspect ratio (9:16 / 1:1 / original), resolution, quality preset,
  and target-file-size (bitrate-calculated) export options
- Storage Manager: Auto-Clean toggle, Clear Video Cache, Deep Clean
- Global activity_log.json with "Welcome back" session recap
- Global settings.json for cross-session preferences
- Full CLI menu loop in whop.py tying every module together
- docs/USER_GUIDE.md, DEVELOPER_GUIDE.md, SHARING_GUIDE.md

Fixed
- transcript.py referenced project.project_path, which didn't exist on
  VideoProject (it's project_folder) -- transcripts were silently never
  being saved. VideoProject now exposes both, and every path the app
  needs is a named attribute on the class.
- config.py had a hardcoded Windows-specific absolute path
  (C:\Users\Victorjames\...) as ROOT. Now derived from the toolkit's own
  file location, so it works on any machine/OS without editing.
- Source video downloads are now forced to .mp4 via yt-dlp's merge/convert
  settings for consistent editing-software compatibility.

## v0.1

Added
- Config
- Utils
- Project structure

Fixed
- Import issues

Improved
- Folder organization
