import re
import os

# Define segments with start time and name
segments = [
    ("00:34:06", "00:41:40", "01_opening_remarks_sherry", "Opening remarks by Sherry"),
    ("00:41:40", "01:10:02", "02_dr_vivian_balakrishnan", "Dr Vivian Balakrishnan (MFA): second brain workflows, AI adoption, personal understanding, and accountability"),
    ("01:10:02", "01:25:07", "03_gavriel_cohen_nanoco", "Gavriel Cohen (NanoCo): NanoClaw guardrails, container isolation, and safe autonomous pull request agents"),
    ("01:25:07", "01:48:21", "04_thibault_sottiaux_openai", "Thibault Sottiaux (OpenAI): Codex across the software lifecycle, agent reviews, and approval fatigue"),
    ("01:48:21", "02:03:39", "05_dr_feng_yuzhang_govtech", "Dr Feng Yuzhang (GovTech Singapore): AI native government services, sovereign harnesses, and public sector deployment"),
    ("02:03:39", "02:14:53", "06_phil_hedayatnia_airfoil", "Phil Hedayatnia (Airfoil): design intent, human taste, and keeping AI products from flattening into sameness"),
    ("02:14:53", "02:22:53", "07_annie_luo_google", "Annie Luo (Google): the friction worth keeping in shopping, travel, and subjective AI UX"),
    ("02:22:53", "02:23:13", "08_break_morning_coffee", "Break: Morning coffee"),
    ("02:23:13", "02:41:34", "09_keziah_meditation", "Keziah: guided sensory meditation with a vibe coded particle visualizer"),
    ("02:41:34", "03:01:11", "10_jimmy_lai_vercel", "Jimmy Lai (Vercel): framework ergonomics for agent first developers, docs, and fast shipping"),
    ("03:01:11", "03:11:13", "11_vedran_jukic_daytona", "Vedran Jukic (Daytona): why autonomous agents need sandboxes, isolation, and strict boundaries"),
    ("03:11:13", "03:21:09", "12_vaishant_rohan_greptile", "Vaishant Kameswaran & Rohan Kumar (Greptile): what five million vibe coded PRs reveal about agent bug profiles"),
    ("03:21:09", "03:32:54", "13_yuntong_zhang_sonar", "Yuntong Zhang (Sonar): code quality agents, remediation loops, and executable evals"),
    ("03:32:54", "03:42:10", "14_eugene_cheah_featherless", "Eugene Cheah (Featherless): what people use open models for, from local laptops to coding"),
    ("03:42:10", "03:54:00", "15_max_buckley_exa_ai", "Max Buckley (Exa AI): what comes next when software scarcity and coding costs collapse"),
    ("03:54:00", "04:09:04", "16_mark_doyle_stripe", "Mark Doyle (Stripe): Minions, one shot coding agents, and the LLM judge loop"),
    ("04:09:04", "04:20:24", "17_li_hau_tan_simular", "Li Hau Tan (Simular): computer use agents that click, type, and operate legacy software"),
    ("04:20:24", "05:33:27", "18_break_lunch", "Break: Lunch"),
    ("05:33:27", "05:56:08", "19_ryo_lu_cursor", "Ryo Lu (Cursor): designing Cursor 3, Baby Cursor, and software that feels like play"),
    ("05:56:08", "06:08:04", "20_aosheng_ran_figma", "Aosheng Ran (Figma): multi modal, multi player AI canvases for divergent co creation"),
    ("06:08:04", "06:19:19", "21_selim_arguel_menlo", "Selim Arguel (Menlo Research): sim to real pipelines, vibe coded robotics, and open source humanoids"),
    ("06:19:19", "06:30:19", "22_alberto_taiuti_reactor", "Alberto Taiuti (Reactor): world models, real time video, and generative software primitives"),
    ("06:30:19", "06:40:53", "23_jan_liphardt_openmind", "Jan Liphardt (OpenMind): the Android moment for robots, embodied AI, and social intelligence"),
    ("06:40:53", "06:51:45", "24_andrew_tan_groq", "Andrew Tan (Groq): GroqCloud, low latency inference, custom hardware, and global routing"),
    ("06:51:45", "07:02:11", "25_daria_soboleva_cerebras", "Daria Soboleva (Cerebras): scaling MoE training past GPU communication bottlenecks"),
    ("07:02:11", "07:02:42", "26_break_afternoon", "Break: Afternoon"),
    ("07:02:42", "07:33:02", "27_keziah_afternoon_reset", "Keziah: afternoon sensory reset with a vibe coded particle visualizer"),
    ("07:33:02", "07:55:31", "28_zixuan_li_z_ai", "Zixuan Li (Z ai): GLM 5.1, open models, and long horizon task reliability"),
    ("07:55:31", "08:07:29", "29_boris_starkov_elevenlabs", "Boris Starkov (ElevenLabs): speech engines, turn taking, and conversational voice agents"),
    ("08:07:29", "08:19:29", "30_jackman_ong_prime_intellect", "Jackman Ong (Prime Intellect): recursive language models, memory, and long running agents"),
    ("08:19:29", "08:30:10", "31_michelle_julia_bluelabs", "Michelle Julia (Bluelabs): emotionally intelligent AI for trust, negotiation, and long term relationships"),
    ("08:30:10", "08:41:33", "32_jacky_mok_reka", "Jacky Mok (Reka): from language models to physical intelligence and world models"),
    ("08:41:33", "08:53:58", "33_gokul_srinivasan_antim", "Gokul Srinivasan (Antim Labs): simulation, games, and faster robotics training loops"),
    ("08:53:58", "09:02:39", "34_wei_wei_hsu_lentil", "Wei Wei Hsu (Lentil): eastern product building, cultural context, and local storytelling"),
    ("09:02:39", "09:15:05", "35_anun_joshi_bland", "Anun Joshi (Bland): voice AI failure modes beyond the model itself"),
    ("09:15:05", "09:26:24", "36_linh_nguyen_obello", "Linh Nguyen (Obello): beyond flat design output, editable brand systems, and AI creative ops"),
    ("09:26:24", "09:38:59", "37_stefania_druga_sakana", "Stefania Druga (Sakana): sovereign AI, local model ecosystems, and Japan specific deployment"),
    ("09:38:59", "10:01:52", "38_swyx_agent_lab", "swyx: the agent lab nation, agent harnesses, evals, and enterprise deployment"),
]

def time_to_seconds(t):
    """Convert HH:MM:SS to total seconds."""
    parts = t.split(":")
    return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])

def parse_srt(filepath):
    """Parse SRT file into list of (start_sec, end_sec, text) tuples."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Split into blocks by double newlines
    blocks = re.split(r"\n\n+", content.strip())
    entries = []

    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 2:
            continue

        # Find the timestamp line
        ts_line = None
        ts_idx = None
        for i, line in enumerate(lines):
            if "-->" in line:
                ts_line = line
                ts_idx = i
                break

        if ts_line is None:
            continue

        # Parse timestamps
        match = re.match(r"(\d{2}:\d{2}:\d{2}),\d{3}\s*-->\s*(\d{2}:\d{2}:\d{2}),\d{3}", ts_line)
        if not match:
            continue

        start = time_to_seconds(match.group(1))
        end = time_to_seconds(match.group(2))
        text = " ".join(lines[ts_idx + 1:]).strip()

        if text:
            entries.append((start, end, text))

    return entries

def entries_to_text(entries):
    """Convert entries to clean paragraph text."""
    # Group entries into paragraphs based on proximity
    paragraphs = []
    current_para = []

    for i, (start, end, text) in enumerate(entries):
        current_para.append(text)
        # If there's a gap > 3 seconds to next entry, start a new paragraph
        if i < len(entries) - 1:
            next_start = entries[i + 1][0]
            if next_start - end > 3:
                paragraphs.append(" ".join(current_para))
                current_para = []

    if current_para:
        paragraphs.append(" ".join(current_para))

    return "\n\n".join(paragraphs)

def main():
    srt_file = "aie_singapore_full.en.srt"
    output_dir = "sessions"

    os.makedirs(output_dir, exist_ok=True)

    print("Parsing SRT file...")
    entries = parse_srt(srt_file)
    print(f"Found {len(entries)} subtitle entries")

    for start_time, end_time, filename, description in segments:
        start_sec = time_to_seconds(start_time)
        end_sec = time_to_seconds(end_time)

        # Filter entries in this time range
        segment_entries = [
            (s, e, t) for s, e, t in entries
            if s >= start_sec and s < end_sec
        ]

        if not segment_entries:
            print(f"  No entries for {filename} ({start_time} - {end_time})")
            continue

        # Convert to clean text
        text = entries_to_text(segment_entries)

        # Write markdown file
        md_path = os.path.join(output_dir, f"{filename}.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(f"# {description}\n\n")
            f.write(f"**Timestamp:** {start_time} - {end_time}\n\n")
            f.write("---\n\n")
            f.write(text)
            f.write("\n")

        word_count = len(text.split())
        print(f"  Created {md_path} ({word_count} words, {len(segment_entries)} entries)")

    print(f"\nDone! {len(segments)} segment files created in {output_dir}/")

if __name__ == "__main__":
    main()
