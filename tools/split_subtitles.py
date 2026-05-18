import re
import os
import argparse


def time_to_seconds(t):
    """Convert HH:MM:SS to total seconds."""
    parts = t.split(":")
    return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])


def slugify_segment(index, description):
    """Generate a filename slug from a segment description."""
    num = f"{index:02d}"

    if description.lower().startswith("break:"):
        name_part = description
    elif ":" in description:
        name_part = description.split(":")[0]
    else:
        name_part = description

    slug = name_part.lower()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s-]+", "_", slug)
    slug = slug.strip("_")
    if len(slug) > 60:
        slug = slug[:60].rsplit("_", 1)[0]

    return f"{num}_{slug}"


def parse_segments_file(filepath):
    """Parse a segments file in the format: HH:MM:SS - Description.

    Returns list of (start_time, end_time, filename, description) tuples.
    End times are calculated from the next segment's start time.
    """
    raw = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            match = re.match(r"(\d{2}:\d{2}:\d{2})\s*-\s*(.+)", line)
            if match:
                raw.append((match.group(1), match.group(2)))

    segments = []
    for i, (start, desc) in enumerate(raw):
        end = raw[i + 1][0] if i < len(raw) - 1 else None
        filename = slugify_segment(i + 1, desc)
        segments.append((start, end, filename, desc))

    return segments


def parse_srt(filepath):
    """Parse SRT file into list of (start_sec, end_sec, text) tuples."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    blocks = re.split(r"\n\n+", content.strip())
    entries = []

    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 2:
            continue

        ts_line = None
        ts_idx = None
        for i, line in enumerate(lines):
            if "-->" in line:
                ts_line = line
                ts_idx = i
                break

        if ts_line is None:
            continue

        match = re.match(
            r"(\d{2}:\d{2}:\d{2}),\d{3}\s*-->\s*(\d{2}:\d{2}:\d{2}),\d{3}", ts_line
        )
        if not match:
            continue

        start = time_to_seconds(match.group(1))
        end = time_to_seconds(match.group(2))
        text = " ".join(lines[ts_idx + 1 :]).strip()

        if text:
            entries.append((start, end, text))

    return entries


def entries_to_text(entries):
    """Convert entries to clean paragraph text."""
    paragraphs = []
    current_para = []

    for i, (start, end, text) in enumerate(entries):
        current_para.append(text)
        if i < len(entries) - 1:
            next_start = entries[i + 1][0]
            if next_start - end > 3:
                paragraphs.append(" ".join(current_para))
                current_para = []

    if current_para:
        paragraphs.append(" ".join(current_para))

    return "\n\n".join(paragraphs)


def main():
    parser = argparse.ArgumentParser(
        description="Split an SRT subtitle file into session transcripts."
    )
    parser.add_argument("srt_file", help="Path to the SRT file")
    parser.add_argument(
        "--segments",
        required=True,
        help="Path to segments definition file (format: HH:MM:SS - Description)",
    )
    parser.add_argument(
        "--output-dir",
        default="sessions",
        help="Output directory for session files (default: sessions)",
    )
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    print(f"Parsing segments from {args.segments}...")
    segments = parse_segments_file(args.segments)
    print(f"Found {len(segments)} segments")

    print(f"Parsing SRT file {args.srt_file}...")
    entries = parse_srt(args.srt_file)
    print(f"Found {len(entries)} subtitle entries")

    last_srt_end = entries[-1][1] if entries else 0

    for start_time, end_time, filename, description in segments:
        start_sec = time_to_seconds(start_time)
        end_sec = time_to_seconds(end_time) if end_time else last_srt_end

        segment_entries = [
            (s, e, t) for s, e, t in entries if s >= start_sec and s < end_sec
        ]

        if not segment_entries:
            print(f"  No entries for {filename} ({start_time} - {end_time or 'end'})")
            continue

        text = entries_to_text(segment_entries)

        md_path = os.path.join(args.output_dir, f"{filename}.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(f"# {description}\n\n")
            f.write(f"**Timestamp:** {start_time} - {end_time or 'end'}\n\n")
            f.write("---\n\n")
            f.write(text)
            f.write("\n")

        word_count = len(text.split())
        print(f"  Created {md_path} ({word_count} words, {len(segment_entries)} entries)")

    print(f"\nDone! {len(segments)} segment files created in {args.output_dir}/")


if __name__ == "__main__":
    main()
