# Tools

Utility scripts used to process the AIE Singapore Day 1 video and subtitles.

## Prerequisites

### Source files

You need the conference MP4 video and SRT subtitles. Download them with [yt-dlp](https://github.com/yt-dlp/yt-dlp):

```bash
yt-dlp --write-auto-sub --sub-format srt --sub-lang en --skip-download -o "conference" "https://www.youtube.com/watch?v=_xQnSNlBP_w"
yt-dlp -o "conference" "https://www.youtube.com/watch?v=_xQnSNlBP_w"
```

Adjust filenames and paths to match your setup.

### Python dependencies

Both scripts use the project dependencies defined in `pyproject.toml`. Install them with:

```bash
uv sync
```

You also need **ffmpeg** and **ffprobe** on your PATH (used by `slide_extractor.py` for frame extraction and video info).

---

## slide_extractor.py

Extracts unique presentation slides from the conference MP4 by sampling frames at regular intervals and detecting changes via pixel-difference thresholding.

### Settings used for this conference

| Setting | Value |
|---------|-------|
| Slide ROI (crop region) | `430,0,1490,840` |
| Interval | `15` seconds |
| Change threshold | `2%` |

### Usage

```bash
# Basic extraction with the settings used for this conference
python -m tools.slide_extractor "conference.mp4" \
  --roi 430,0,1490,840 \
  --interval 15 \
  --threshold 2 \
  --organize \
  -o slides
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `-o`, `--output` | `slides` | Output directory |
| `-i`, `--interval` | `15` | Seconds between frame checks |
| `-t`, `--threshold` | `50` | % of pixels that must change to count as a new slide (0–100) |
| `--roi` | full frame | Crop region as `x,y,w,h` |
| `--organize` / `--no-organize` | `--no-organize` | Sort slides into per-speaker subfolders |
| `-s`, `--start` | `0` | Start timestamp in seconds |
| `-d`, `--duration` | full video | Process only N seconds from start |

---

## split_subtitles.py

Splits the full SRT subtitle file into per-speaker markdown transcripts based on a hardcoded session schedule.

### Usage

```bash
python -m tools.split_subtitles
```

This reads the SRT file and writes individual `.md` transcript files. The session schedule (speaker names, timestamps) is defined at the top of the script. Update the `srt_file` and `output_dir` variables inside `split_subtitles.py` to match your file paths.
