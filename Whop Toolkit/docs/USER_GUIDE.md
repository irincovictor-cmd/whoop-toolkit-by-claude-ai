# Whop Toolkit — User Guide

This guide assumes you've never used a command line before. Follow it top to
bottom once, and you'll have a working toolkit.

Whop Toolkit runs entirely on your own computer. There's no app to open, no
account to log into — you type commands into a terminal window and the
toolkit does the rest. Everything it downloads and creates is saved into
plain folders on your hard drive.

---

## Part 1 — Installing the Requirements

You need three things installed: **Python**, **FFmpeg**, and the Python
packages this toolkit uses (yt-dlp, etc.). Pick your operating system below.

### Windows

**1. Install Python**
- Go to https://www.python.org/downloads/
- Download the latest Python 3 installer.
- Run it. **Important:** on the first install screen, check the box that
  says **"Add python.exe to PATH"** before clicking Install. If you miss
  this, Windows won't recognize the `python` command later.
- To check it worked, open the **Start Menu**, type `cmd`, press Enter to
  open Command Prompt, and type:
  ```
  python --version
  ```
  You should see something like `Python 3.12.x`.

**2. Install FFmpeg**
- Go to https://www.gyan.dev/ffmpeg/builds/ and download the
  "release essentials" build (a `.zip` file).
- Extract the zip somewhere permanent, e.g. `C:\ffmpeg`.
- Add it to your PATH so Windows can find it:
  1. Press Start, search "Environment Variables", open
     **"Edit the system environment variables"**.
  2. Click **Environment Variables**.
  3. Under "System variables", find `Path`, click **Edit**, click **New**,
     and add `C:\ffmpeg\bin` (or wherever you extracted it, with `\bin` at
     the end).
  4. Click OK on everything, then **close and reopen** Command Prompt.
- Check it worked:
  ```
  ffmpeg -version
  ```

**3. Install the Python packages**
- In Command Prompt, navigate to the Whop Toolkit folder, e.g.:
  ```
  cd Desktop\Whop Toolkit
  ```
- Install everything the toolkit needs:
  ```
  pip install -r requirements.txt
  ```

### macOS

**1. Install Homebrew** (a package manager — skip if you already have it)
- Open **Terminal** (Cmd+Space, type "Terminal", press Enter).
- Paste this and press Enter:
  ```
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  ```
- Follow the on-screen instructions (it may ask for your Mac password).

**2. Install Python and FFmpeg with Homebrew**
```
brew install python ffmpeg
```
- Check both worked:
  ```
  python3 --version
  ffmpeg -version
  ```

**3. Install the Python packages**
- In Terminal, navigate to the Whop Toolkit folder, e.g.:
  ```
  cd ~/Desktop/"Whop Toolkit"
  ```
- Install everything the toolkit needs:
  ```
  pip3 install -r requirements.txt
  ```

---

## Part 2 — Running the Toolkit

From inside the `Whop Toolkit` folder in your terminal:

- **Windows:** `python whop.py`
- **macOS:** `python3 whop.py`

The first time you run it, you'll see a welcome message (it'll say this
looks like your first run). After that, it'll greet you with a short recap
of what you did last session.

You'll then see the main menu:

```
=== Whop Toolkit ===
  1. Transcript (fetch/generate captions for a video)
  2. Top 5 Best Scene Detection
  3. Video Cropper
  4. Storage Manager
  5. Exit
```

Type a number and press Enter to pick an option.

### Option 1 — Transcript
Paste a YouTube URL when asked. The toolkit will:
- Try to grab YouTube's own captions first (instant, no setup needed).
- If the video has no captions, it downloads the audio and transcribes it
  locally using Whisper. You'll be asked to pick a model:
  - **base** — fastest, good enough for finding scenes.
  - **small** — a balance of speed and accuracy.
  - **medium** — most accurate, but slowest on an average laptop.
- The result is saved as `transcript.txt` and `transcript.srt` inside that
  video's project folder.

### Option 2 — Top 5 Best Scene Detection
Pick a video that already has a transcript. The toolkit analyzes the text
and prints (and saves) its Top 5 picks for short-form clips, with
timestamps, a summary, and why each was chosen. Feel free to copy that
block and paste it into ChatGPT or Claude for a second opinion.

### Option 3 — Video Cropper
Pick a video, then choose:
- **Cached scene** — type `1` through `5` to instantly crop one of the
  scenes found in Option 2.
- **Manual** — type your own start/end timestamps. You'll be asked if you
  want to save that clip's timestamps for next time.

Then you'll configure the export:
- **Aspect ratio:** 9:16 (vertical, for Reels/TikTok/Shorts), 1:1
  (square), or Original.
- **Resolution:** 1080p, 720p, or Original.
- **Quality:** high, balanced, or small.
- **Target file size (optional):** e.g. type `50` to keep the clip under
  50MB — useful for platforms with upload size limits.

The finished clip (and its matching transcript/subtitle file) is saved
into that video's `clips` folder.

### Option 4 — Storage Manager
Video files are the only thing that eat up serious disk space. This menu
helps you manage that:
- **Toggle Auto-Clean** — when ON, the full source video is automatically
  deleted right after you crop a clip from it, keeping only the small
  transcript, scene cache, and cropped clips.
- **Clear Video Cache** — deletes every saved source video across all
  your projects in one go, but keeps every transcript and clip intact.
- **Deep Clean** — deletes one video's entire project folder, including
  everything inside it. This can't be undone.

---

## Part 3 — Where Everything Is Saved

```
Whop Toolkit/
  projects/
    <video title>/
      info.json           <- video metadata
      transcripts/
        transcript.txt
        transcript.srt
      scenes.json          <- cached Top 5, used by the cropper
      scenes.txt
      source.mp4            <- full downloaded video (deleted by Auto-Clean)
      clips/
        scene_1.mp4
        scene_1.txt
        scene_1.srt
  activity_log.json       <- your recent session history
  settings.json           <- your Auto-Clean preference
```

Nothing is stored in the cloud. If you delete the `Whop Toolkit` folder,
everything is gone — so back it up if you care about keeping old clips.

---

## Troubleshooting

- **"python is not recognized"** (Windows) — Python wasn't added to PATH.
  Re-run the installer and check the "Add to PATH" box, or search
  "Add Python to PATH Windows" for a fix without reinstalling.
- **"ffmpeg is not recognized" / "command not found"** — FFmpeg isn't on
  your PATH. Re-check the PATH steps above, and make sure you opened a
  *new* terminal window after changing it.
- **Whisper transcription is very slow** — try the `base` model instead
  of `small`/`medium`, especially on an older laptop.
- Errors are always saved to `logs/whop.log` — check there for details if
  something fails silently.
