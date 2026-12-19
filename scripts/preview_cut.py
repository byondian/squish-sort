#!/usr/bin/env python3
"""Cuts the App Store preview video out of one long simulator recording.

With "-previewDemo" the app plays each scene by itself and notes when it began (marks.txt, lines
"PREVIEW-MARK <scene> start <time>"); the workflow notes the time the recording began (t0.txt). This
keeps a set stretch of each scene, speeds some up, joins them and writes an 886 x 1920, 30 frames a
second H.264 file with a silent stereo track, which is what App Store Connect asks of a 6.9 inch
iPhone preview (15 to 30 seconds).

Usage: python3 scripts/preview_cut.py <folder with raw.mov, marks.txt, t0.txt> <output.mp4>
"""
import os, re, subprocess, sys

# Scene, seconds after its mark where the cut starts and ends, and its speed, in the order shown.
PLAN = [("snake", 0.7, 7.6, 1.0), ("sort", -0.9, 10.0, 1.3), ("reveal", 0.2, 6.0, 1.0), ("home", -1.6, 2.4, 1.0)]
# The recording's clock only starts at the first change on screen after "Recording started", which is
# about this long after t0 was noted, so everything shows this much later in the file than its mark says.
LATE = 1.9


def main():
    src, out = sys.argv[1], sys.argv[2]
    t0 = float(open(os.path.join(src, "t0.txt")).read().strip())
    marks = {}
    for line in open(os.path.join(src, "marks.txt"), errors="ignore"):
        m = re.search(r"PREVIEW-MARK (\S+) start ([0-9.]+)", line)
        if m:
            marks[m.group(1)] = float(m.group(2)) - t0     # the last mark of a scene wins
    print("marks (seconds into the recording):", marks)
    parts, labels, total = [], [], 0.0
    for i, (scene, lead, end, speed) in enumerate(PLAN):
        if scene not in marks:
            print(f"scene {scene} has no mark; left out")
            continue
        a, b = marks[scene] + LATE + lead, marks[scene] + LATE + end
        total += (b - a) / speed
        parts.append(f"[0:v]fps=30,trim=start={a:.3f}:end={b:.3f},setpts=(PTS-STARTPTS)/{speed},fps=30,"
                     f"scale=886:1920:flags=lanczos,setsar=1[v{i}]")
        labels.append(f"[v{i}]")
    if not labels:
        raise SystemExit("no scenes found")
    print(f"{len(labels)} scenes, about {total:.1f} seconds")
    graph = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(labels)}:v=1:a=0[v]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(src, "raw.mov"),
                    "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-filter_complex", graph, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p",
                    "-b:v", "9M", "-maxrate", "10M", "-bufsize", "20M", "-r", "30",
                    "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out], check=True)
    if not 15 <= total <= 30:
        print(f"::warning::The preview is {total:.1f} s; Apple wants 15 to 30.")


if __name__ == "__main__":
    main()
