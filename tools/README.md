# Tools

Utility scripts used to process the AIE Singapore video and subtitles.

## Prerequisites

### Source files

You need the conference video and SRT subtitles. Download them with [yt-dlp](https://github.com/yt-dlp/yt-dlp):

```bash
yt-dlp --write-auto-sub --sub-format srt --sub-lang en --skip-download -o "conference" "URL"
yt-dlp -o "conference" "URL"
```

Adjust filenames and paths to match your setup.

### Python dependencies

Both scripts use the project dependencies defined in `pyproject.toml`. Install them with:

```bash
uv sync
```

You also need **ffmpeg** and **ffprobe** on your PATH (used by `slide_extractor.py` for frame extraction and video info).

---

## Segments files

Session timestamps are defined in simple text files under `tools/`:

- `tools/segments_day1.txt`
- `tools/segments_day2.txt`

Format: one segment per line as `HH:MM:SS - Description`. End times are calculated automatically from the next segment's start time.

---

## slide_extractor.py

Extracts unique presentation slides from the conference video by sampling frames at regular intervals and detecting changes via pixel-difference thresholding.

### Settings used for this conference

| Setting | Value |
|---------|-------|
| Slide ROI (crop region) | `430,0,1490,840` |
| Interval | `15` seconds |
| Change threshold | `2%` |

### Usage

```bash
# Day 1
uv run slide-extract conference.webm \
  --segments tools/segments_day1.txt \
  --roi 430,0,1490,840 \
  --interval 15 \
  --threshold 2 \
  --organize \
  -o slides/day_1

# Day 2
uv run slide-extract conference.webm \
  --segments tools/segments_day2.txt \
  --roi 430,0,1490,840 \
  --interval 15 \
  --threshold 2 \
  --organize \
  -o slides/day_2
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `-o`, `--output` | `slides` | Output directory |
| `--segments` | none | Path to segments file (required with `--organize`) |
| `-i`, `--interval` | `15` | Seconds between frame checks |
| `-t`, `--threshold` | `50` | % of pixels that must change to count as a new slide (0–100) |
| `--roi` | full frame | Crop region as `x,y,w,h` |
| `--organize` / `--no-organize` | `--no-organize` | Sort slides into per-speaker subfolders using segments file |
| `-s`, `--start` | `0` | Start timestamp in seconds |
| `-d`, `--duration` | full video | Process only N seconds from start |

---

## split_subtitles.py

Splits the full SRT subtitle file into per-speaker markdown transcripts based on a segments definition file.

### Usage

```bash
# Day 1
uv run python tools/split_subtitles.py conference.en.srt \
  --segments tools/segments_day1.txt \
  --output-dir transcripts/day_1

# Day 2
uv run python tools/split_subtitles.py conference.en.srt \
  --segments tools/segments_day2.txt \
  --output-dir transcripts/day_2
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--segments` | required | Path to segments definition file |
| `--output-dir` | `sessions` | Output directory for transcript markdown files |
