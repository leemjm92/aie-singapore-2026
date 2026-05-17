"""Extract presentation slides from MP4 video files using computer vision."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import click
import cv2
import numpy as np


# Transcript folders and their time ranges (HH:MM:SS start - end)
TRANSCRIPT_SCHEDULE: list[tuple[str, float, float]] = [
    ("01_opening_remarks_sherry", "00:34:06", "00:41:40"),
    ("02_dr_vivian_balakrishnan", "00:41:40", "01:10:02"),
    ("03_gavriel_cohen_nanoco", "01:10:02", "01:25:07"),
    ("04_thibault_sottiaux_openai", "01:25:07", "01:48:21"),
    ("05_dr_feng_yuzhang_govtech", "01:48:21", "02:03:39"),
    ("06_phil_hedayatnia_airfoil", "02:03:39", "02:14:53"),
    ("07_annie_luo_google", "02:14:53", "02:22:53"),
    ("08_break_morning_coffee", "02:22:53", "02:23:13"),
    ("09_keziah_meditation", "02:23:13", "02:41:34"),
    ("10_jimmy_lai_vercel", "02:41:34", "03:01:11"),
    ("11_vedran_jukic_daytona", "03:01:11", "03:11:13"),
    ("12_vaishant_rohan_greptile", "03:11:13", "03:21:09"),
    ("13_yuntong_zhang_sonar", "03:21:09", "03:32:54"),
    ("14_eugene_cheah_featherless", "03:32:54", "03:42:10"),
    ("15_max_buckley_exa_ai", "03:42:10", "03:54:00"),
    ("16_mark_doyle_stripe", "03:54:00", "04:09:04"),
    ("17_li_hau_tan_simular", "04:09:04", "04:20:24"),
    ("18_break_lunch", "04:20:24", "05:33:27"),
    ("19_ryo_lu_cursor", "05:33:27", "05:56:08"),
    ("20_aosheng_ran_figma", "05:56:08", "06:08:04"),
    ("21_selim_arguel_menlo", "06:08:04", "06:19:19"),
    ("22_alberto_taiuti_reactor", "06:19:19", "06:30:19"),
    ("23_jan_liphardt_openmind", "06:30:19", "06:40:53"),
    ("24_andrew_tan_groq", "06:40:53", "06:51:45"),
    ("25_daria_soboleva_cerebras", "06:51:45", "07:02:11"),
    ("26_break_afternoon", "07:02:11", "07:02:42"),
    ("27_keziah_afternoon_reset", "07:02:42", "07:33:02"),
    ("28_zixuan_li_z_ai", "07:33:02", "07:55:31"),
    ("29_boris_starkov_elevenlabs", "07:55:31", "08:07:29"),
    ("30_jackman_ong_prime_intellect", "08:07:29", "08:19:29"),
    ("31_michelle_julia_bluelabs", "08:19:29", "08:30:10"),
    ("32_jacky_mok_reka", "08:30:10", "08:41:33"),
    ("33_gokul_srinivasan_antim", "08:41:33", "08:53:58"),
    ("34_wei_wei_hsu_lentil", "08:53:58", "09:02:39"),
    ("35_anun_joshi_bland", "09:02:39", "09:15:05"),
    ("36_linh_nguyen_obello", "09:15:05", "09:26:24"),
    ("37_stefania_druga_sakana", "09:26:24", "09:38:59"),
    ("38_swyx_agent_lab", "09:38:59", "10:01:52"),
]


def parse_hms(hms: str) -> float:
    """Convert HH:MM:SS to total seconds."""
    h, m, s = hms.split(":")
    return int(h) * 3600 + int(m) * 60 + int(s)


def build_schedule() -> list[tuple[str, float, float]]:
    """Build the sorted schedule from TRANSCRIPT_SCHEDULE."""
    return [(name, parse_hms(start), parse_hms(end)) for name, start, end in TRANSCRIPT_SCHEDULE]


def find_transcript(timestamp: float, schedule: list[tuple[str, float, float]]) -> str | None:
    """Find which transcript folder a timestamp belongs to."""
    for name, start, end in schedule:
        if start <= timestamp < end:
            return name
    return None


def get_video_info(video_path: str) -> dict:
    """Use ffprobe to get video metadata."""
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        video_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        click.echo(f"Error running ffprobe: {result.stderr}", err=True)
        sys.exit(1)
    return json.loads(result.stdout)


def extract_frame_at(video_path: str, timestamp_sec: float) -> bytes | None:
    """Extract a single frame at a given timestamp using ffmpeg."""
    cmd = [
        "ffmpeg",
        "-ss", str(timestamp_sec),
        "-i", video_path,
        "-vframes", "1",
        "-f", "rawvideo",
        "-pix_fmt", "bgr24",
        "-an",
        "-y",
        "pipe:1",
    ]
    result = subprocess.run(cmd, capture_output=True, timeout=30)
    if result.returncode != 0 or len(result.stdout) == 0:
        return None
    return result.stdout


def crop_roi(frame: np.ndarray, roi: tuple[int, int, int, int]) -> np.ndarray:
    """Crop frame to the given region of interest (x, y, w, h)."""
    x, y, w, h = roi
    return frame[y : y + h, x : x + w]


def frames_differ(frame_a: np.ndarray, frame_b: np.ndarray, threshold: float) -> bool:
    """Return True if the percentage of changed pixels exceeds the threshold (0-100)."""
    if frame_a.shape != frame_b.shape:
        frame_b = cv2.resize(frame_b, (frame_a.shape[1], frame_a.shape[0]))

    gray_a = cv2.cvtColor(frame_a, cv2.COLOR_BGR2GRAY)
    gray_b = cv2.cvtColor(frame_b, cv2.COLOR_BGR2GRAY)

    diff = cv2.absdiff(gray_a, gray_b)
    _, thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
    changed_pixels = np.count_nonzero(thresh)
    total_pixels = thresh.size
    change_pct = (changed_pixels / total_pixels) * 100

    return change_pct >= threshold


def extract_slides(
    video_path: str,
    output_dir: str,
    interval_sec: float = 15.0,
    threshold: float = 50.0,
    roi: tuple[int, int, int, int] | None = None,
    start_sec: float = 0.0,
    max_duration: float | None = None,
    organize: bool = False,
) -> list[tuple[float, str]]:
    """Extract unique slides from a video file.

    Returns a list of (timestamp_seconds, file_path) tuples.
    If organize=True, saves into subfolders named by transcript.
    """
    info = get_video_info(video_path)

    video_stream = None
    for stream in info.get("streams", []):
        if stream.get("codec_type") == "video":
            video_stream = stream
            break

    if video_stream is None:
        click.echo("Error: No video stream found in file.", err=True)
        sys.exit(1)

    width = int(video_stream["width"])
    height = int(video_stream["height"])
    duration_sec = float(info["format"].get("duration", 0))

    effective_end = duration_sec
    if max_duration:
        effective_end = min(start_sec + max_duration, duration_sec)

    click.echo(f"Video: {video_path}")
    click.echo(f"  Resolution: {width}x{height}  |  Duration: {duration_sec:.1f}s")
    if start_sec > 0 or max_duration:
        click.echo(f"  Processing from {start_sec:.0f}s to {effective_end:.0f}s")
    if roi:
        click.echo(f"  ROI crop: x={roi[0]} y={roi[1]} w={roi[2]} h={roi[3]}")
    click.echo(f"  Interval: {interval_sec}s  |  Change threshold: {threshold}%")
    if organize:
        click.echo(f"  Organizing into transcript subfolders")
    click.echo()

    schedule = build_schedule() if organize else []
    # Track slide count per transcript folder
    folder_counters: dict[str, int] = {}

    os.makedirs(output_dir, exist_ok=True)

    saved: list[tuple[float, str]] = []
    last_slide: np.ndarray | None = None

    timestamp = start_sec
    while timestamp < effective_end:
        raw = extract_frame_at(video_path, timestamp)
        if raw is None:
            click.echo(f"  [skip] t={timestamp:.1f}s  (could not decode frame)", err=True)
            timestamp += interval_sec
            continue

        frame = np.frombuffer(raw, dtype=np.uint8).reshape((height, width, 3))

        if roi:
            processed = crop_roi(frame, roi)
        else:
            processed = frame

        is_new = last_slide is None or frames_differ(last_slide, processed, threshold)
        if is_new:
            last_slide = processed

            if organize:
                folder_name = find_transcript(timestamp, schedule)
                if folder_name is None:
                    timestamp += interval_sec
                    continue
                folder_counters[folder_name] = folder_counters.get(folder_name, 0) + 1
                slide_idx = folder_counters[folder_name]
                talk_dir = os.path.join(output_dir, folder_name)
                os.makedirs(talk_dir, exist_ok=True)
                filename = f"slide_{slide_idx:02d}.png"
                path = os.path.join(talk_dir, filename)
            else:
                slide_num = len(saved) + 1
                minutes = int(timestamp) // 60
                seconds = int(timestamp) % 60
                filename = f"slide_{slide_num:04d}_{minutes:02d}m{seconds:02d}s.png"
                path = os.path.join(output_dir, filename)

            cv2.imwrite(path, processed)
            saved.append((timestamp, path))

            ts_str = f"{int(timestamp)//60:02d}m{int(timestamp)%60:02d}s"
            label = folder_name if organize else filename
            click.echo(f"  t={ts_str:>8s}  -> {label}/{filename if organize else ''}")

        timestamp += interval_sec

    click.echo(f"\nDone. Extracted {len(saved)} slides to {output_dir}/")
    return saved


def parse_roi(value: str) -> tuple[int, int, int, int]:
    """Parse an ROI string 'x,y,w,h' into a tuple of ints."""
    parts = value.split(",")
    if len(parts) != 4:
        raise click.BadParameter("ROI must be in the format x,y,w,h")
    return tuple(int(p) for p in parts)


@click.command()
@click.argument("video", type=click.Path(exists=True, path_type=Path))
@click.option(
    "-o", "--output",
    default=None,
    type=click.Path(path_type=Path),
    help="Output directory for extracted slides. Defaults to '<video_name>_slides/'.",
)
@click.option(
    "-i", "--interval",
    default=15.0,
    type=float,
    show_default=True,
    help="Interval in seconds between frame checks.",
)
@click.option(
    "-t", "--threshold",
    default=50.0,
    type=float,
    show_default=True,
    help="Percentage of pixels that must change (0-100) to consider it a new slide.",
)
@click.option(
    "--roi",
    default=None,
    type=str,
    help="Crop to a fixed region of interest as x,y,w,h (e.g. 430,0,1490,840). "
    "Omit to use the full frame.",
)
@click.option(
    "--organize/--no-organize",
    default=False,
    help="Organize slides into subfolders named by transcript.",
)
@click.option(
    "-d", "--duration",
    default=None,
    type=float,
    show_default="full video",
    help="Only process N seconds of the video (from --start). Useful for testing.",
)
@click.option(
    "-s", "--start",
    default=0.0,
    type=float,
    show_default=True,
    help="Start processing from this timestamp in seconds.",
)
def cli(video: Path, output: Path | None, interval: float, threshold: float, roi: str | None, organize: bool, duration: float | None, start: float) -> None:
    """Extract presentation slides from an MP4 video file.

    Scrubs through VIDEO at regular intervals, detects frame changes
    using pixel-difference thresholds, and saves unique slides as PNG images.

    Use --roi to crop to the slide region (e.g. right side of a livestream).
    Use --organize to sort slides into per-talk folders matching the transcripts.
    """
    if output is None:
        output = Path("slides")

    roi_tuple = parse_roi(roi) if roi else None

    extract_slides(
        video_path=str(video),
        output_dir=str(output),
        interval_sec=interval,
        threshold=threshold,
        roi=roi_tuple,
        start_sec=start,
        max_duration=duration,
        organize=organize,
    )


if __name__ == "__main__":
    cli()
