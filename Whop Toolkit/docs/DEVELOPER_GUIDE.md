# Whop Toolkit — Developer Guide

## Philosophy

CLI only, no database, no GUI. Every persistent thing is a file on disk.
Each module has exactly one job (see the table below) — if you're adding
a feature and can't tell which existing module it belongs in, it probably
needs a new module rather than being bolted onto an existing one.

## Module Responsibilities

| Module | Job | Never does |
|---|---|---|
| `core/project.py` | `VideoProject` — folder layout, path helpers, load/list/create | download, transcribe, score |
| `core/candidate.py` | `CandidateClip` data class | scoring logic |
| `core/logger.py` | writes to `logs/whop.log` | print to console (that's the CLI's job) |
| `core/activity_log.py` | global `activity_log.json`, welcome-back message | per-project data |
| `core/settings.py` | global `settings.json` (currently just auto-clean) | per-project data |
| `classes/transcript_data.py` | `Transcript` / `TranscriptSegment` — the shared shape everything downstream uses | knows nothing about YouTube or Whisper |
| `modules/metadata.py` | `fetch_metadata(url)` via yt-dlp, no download | download the video |
| `modules/transcript.py` | orchestrates YouTube captions → Whisper fallback, caches result | scoring, cropping |
| `modules/analyzer.py` | segments a `Transcript` into candidate time windows | judges quality (that's the scorer) |
| `modules/scorer.py` | scores `CandidateClip`s, returns top N | downloads, writes files |
| `modules/exporter.py` | writes `scenes.json`/`.txt`, clip transcript slices | downloads, crops, scores |
| `modules/downloader.py` | yt-dlp downloads + all ffmpeg cropping/resizing | scoring, transcript logic |
| `modules/storage_manager.py` | auto-clean, clear cache, deep clean | anything unrelated to disk space |
| `modules/clip_selector.py` | CLI prompts for the cropper flow only | filesystem writes, ffmpeg calls |
| `modules/utils.py` | small stateless helpers (timestamps, prompts, file I/O) | anything project-specific |
| `whop.py` | main menu loop, wires modules together | business logic — it should stay thin |

## Data Flow

```
URL
 │
 ▼
metadata.fetch_metadata() ──► VideoProject.create() + save_info()
 │
 ▼
transcript.get_transcript()
   1. cache check (project.has_transcript())
   2. try YouTube captions
   3. else: downloader.download_audio_only() → transcribe_with_whisper()
   → returns Transcript, saved via transcript.save_transcript()
 │
 ▼
analyzer.find_candidate_scenes(transcript) ──► list[CandidateClip] (unscored)
 │
 ▼
scorer.score_candidates(candidates) ──► top 5, sorted, deduped
 │
 ▼
exporter.save_scenes() ──► scenes.json + scenes.txt (cache)
 │
 ▼
(user picks a scene, or enters manual timestamps)
 │
 ▼
downloader.download_source_video() ──► source.mp4 (cached, mp4-forced)
 │
 ▼
downloader.crop_clip() ──► clips/<name>.mp4  (aspect ratio, resolution, bitrate)
 │
 ▼
exporter.export_clip_transcript() ──► clips/<name>.txt + .srt
 │
 ▼
storage_manager.maybe_auto_clean() ──► deletes source.mp4 if the toggle is on
```

## Caching / File-Checking Logic

Every expensive step checks for its own output before running:

- `VideoProject.has_transcript()` → skip re-fetching/re-transcribing.
- `VideoProject.has_scenes()` → cropper's "cached scene" mode reads straight
  from `scenes.json`, no re-analysis.
- `VideoProject.has_source_video()` → `download_source_video()` no-ops if
  `source.mp4` already exists.

This is why `VideoProject` centralizes every path as an attribute
(`transcript_json_path`, `scenes_json_path`, `source_video_path`, etc.) —
any module that needs to check "does this already exist" imports
`VideoProject`, never hardcodes a path string itself.

## Global vs Per-Project State

Two kinds of persistent data:

1. **Per-project** — lives inside `projects/<title>/`. Managed entirely by
   `VideoProject`.
2. **Global** — `activity_log.json` (session history) and `settings.json`
   (auto-clean toggle), both at the project root, managed by
   `core/activity_log.py` and `core/settings.py` respectively. Neither
   module touches `VideoProject` — they're intentionally decoupled so a
   deep-cleaned project doesn't wipe your global history/settings.

## Logging vs Console Output

`print()` is for the user-facing CLI flow (what they typed, what happened).
`core/logger.py`'s `get_logger(name)` is for the debug trail that survives
in `logs/whop.log` — stack traces, ffmpeg's raw stderr, anything a user
would report in a bug but doesn't need to see live. `whop.py`'s top-level
`except Exception` always logs the full traceback before printing a short
friendly message.

## Scoring Logic (modules/scorer.py)

Fully offline, rule-based, no API keys or cost. Each candidate gets
sub-scores for hook phrasing, curiosity gaps, emotional language, story
structure, and how close its length is to `config.IDEAL_CLIP_LENGTH`.
Sub-scores are weighted (`config.SCORE_WEIGHTS`) and normalized to a 0–10
scale. This is intentionally swappable — if you want to add an LLM-based
scorer later, keep the same `CandidateClip` in/out contract and it can
sit alongside or replace `_score_one()` without touching `analyzer.py` or
`exporter.py`.

## Adding a New Menu Option

1. Write the logic in its own `modules/<name>.py` — one job, same rules
   as the table above.
2. Add a `menu_<name>()` function in `whop.py` that just calls into that
   module and handles the CLI back-and-forth.
3. Add it to the `ask_choice()` list in `main()`.
4. Log the completed action with `activity_log.log_activity(...)` so it
   shows up in the next session's welcome message.

## Testing Without Network Access

`yt-dlp`, `youtube_transcript_api`, and `faster_whisper` all require
network/model downloads. When testing offline, stub them at the package
level (see how this was verified during development — a `sys.path`
override with minimal fake `YoutubeDL`/`WhisperModel` classes is enough
to exercise every module's import graph and logic that doesn't need real
data). Anything touching real video/audio content should still be tested
against a real file before shipping — `ffmpeg`'s crop/scale/bitrate flags
in `downloader.py` were verified against a generated test clip.
