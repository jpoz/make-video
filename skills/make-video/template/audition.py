"""Audition recorded music: the same stretch of narration over each candidate track.

  python3 audition.py music/a.mp3 music/b.mp3 [--at 20] [--len 35] [--skip 10]

Writes out/audition/<track>.mp3 and audition.html, a page with one player per track. Each clip is
mixed the way mix.py mixes the film (ducked under the voice, -16 LUFS), so what the user hears is
what the film would sound like. Needs out/voice.wav: run ./make.sh storyboard once first.

--at    where in the film the stretch starts, in seconds (default: the second scene)
--len   how long the stretch is (default 35)
--skip  how far into each track to start, to get past a quiet intro (default 10)
"""

import argparse
import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
ap = argparse.ArgumentParser()
ap.add_argument("tracks", nargs="+")
ap.add_argument("--at", type=float)
ap.add_argument("--len", type=float, default=35, dest="length")
ap.add_argument("--skip", type=float, default=10)
a = ap.parse_args()

tl = json.loads((ROOT / "timeline.json").read_text())
voice = ROOT / "out/voice.wav"
if not voice.exists():
    sys.exit("out/voice.wav is missing: run ./make.sh storyboard first")
at = a.at if a.at is not None else (tl["scenes"][1]["start"] if len(tl["scenes"]) > 1 else 0)
out = ROOT / "out/audition"
out.mkdir(parents=True, exist_ok=True)

rows = []
for track in a.tracks:
    src = Path(track)
    if not src.is_file():
        sys.exit(f"{track} is not a file")
    dst = out / (src.stem + ".mp3")
    fc = (
        "[0:a]aformat=channel_layouts=stereo,highpass=f=40,equalizer=f=2200:t=q:w=0.9:g=-3,"
        f"loudnorm=I=-22.5:TP=-2:LRA=20,afade=t=in:d=0.8,afade=t=out:st={a.length - 3}:d=3[bed];"
        "[1:a]aformat=channel_layouts=stereo,asplit=2[v1][vsc];"
        "[bed][vsc]sidechaincompress=threshold=0.02:ratio=5:attack=25:release=400[m];"
        "[m][v1]amix=inputs=2:normalize=0:weights='0.55 1'[mx];"
        "[mx]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]"
    )
    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y", "-ss", str(a.skip), "-t", str(a.length), "-i", str(src),
        "-ss", str(at), "-t", str(a.length), "-i", str(voice), "-filter_complex", fc, "-map", "[a]", "-b:a", "128k", str(dst),
    ], check=True)
    rows.append(f'<section><h2>{html.escape(src.stem)}</h2><audio controls src="out/audition/{html.escape(dst.name)}"></audio></section>')
    print(f"wrote out/audition/{dst.name}")

page = f"""<!doctype html><meta charset="utf-8"><title>Music audition: {html.escape(tl["title"])}</title>
<style>body{{font:17px/1.5 -apple-system,system-ui,sans-serif;background:#10141f;color:#f2ecdf;max-width:720px;margin:48px auto;padding:0 24px}}
h1{{font-size:26px}}p{{color:#aab}}section{{margin:24px 0;padding:18px 20px;border:1px solid #2a3142;border-radius:12px}}h2{{font-size:19px;margin:0 0 10px}}audio{{width:100%}}</style>
<h1>Music audition</h1>
<p>The same {a.length:.0f} seconds of narration over each track, mixed the way the film mixes them. Pick the one that sounds right.</p>
{"".join(rows)}
"""
(ROOT / "audition.html").write_text(page)
print("wrote audition.html")
