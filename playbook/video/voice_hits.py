"""Compare when the owner starts each sentence with when the reference voice did, scene by scene.

    python3 voice_hits.py --manifest manifest.json --narration narration-v1.json \
        --record HIS_CUT.json --segments receipts/demo-vN-clean-segments.json \
        --words his-words.json --reference-words reference-words.json --out voice-hits.json

The animated scenes are drawn to the reference voice: hits[i] is when its i-th sentence starts.
The owner does not speak at its pace, so after he has recorded, a reveal can land before or after
the words it belongs to (VOICE.md step 6). This reads two transcripts with word times, his
assembled cut's and the reference cut's (the draft render with the reference voice), both made
scene by scene, and prints for every sentence of every animated scene:

    the reference's start, his start, and the difference (his minus the reference's)

A negative difference means the picture trails his words. Scenes where any sentence is more than
--threshold seconds out, either way, are written to voice-hits.json as {"scene id": [his starts]}.
animate.cjs draws a scene named there to those times: give the scene a new take number in the
manifest first, since an existing clip is never drawn again. Scene lengths do not change.

A sentence he left out, or reworded past recognition, has no start of his: it is printed as
"not heard" and its scene is NOT written. Decide that scene by hand and add it to the file.

--record is the booth's record beside his assembled cut; --segments is the clean render's, which
gives each scene's length in the reference cut. Nothing is overwritten.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
from pathlib import Path

WINDOW = 2.5  # seconds after a sentence's reference start in which its first matched word is looked for


def tokens(text: str) -> list[str]:
    return re.sub(r"[^a-z0-9' ]", "", text.lower().replace("-", " ")).split()


def in_scene(words: list[dict], start: float, length: float) -> list[tuple[str, float]]:
    return [(t, w["s"] - start) for w in words if start <= w["s"] < start + length for t in tokens(w["w"])]


def reference_starts(scene: dict, captions: list[dict]) -> list[float]:
    """When the reference voice starts each sentence: the rule animate.cjs uses."""
    starts, begin = [], 0
    for sentence in scene["script"]:
        prefix = " ".join(sentence.split(" ")[:4])
        at = next((i for i, c in enumerate(captions) if i >= begin and c["text"].replace("\n", " ").startswith(prefix)), None)
        if at is None:
            raise SystemExit(f"{scene['id']}: no reference caption starts with {prefix!r}")
        begin = at + 1
        starts.append(captions[at]["start"])
    return starts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for name in ("--manifest", "--narration", "--record", "--segments", "--words", "--reference-words", "--out"):
        ap.add_argument(name, type=Path, required=True)
    ap.add_argument("--threshold", type=float, default=1.0)
    a = ap.parse_args(argv)
    if a.out.exists():
        raise SystemExit(f"{a.out} exists; nothing is overwritten")
    load = lambda p: json.loads(p.read_text(encoding="utf-8"))
    scenes = {s["id"]: s for s in load(a.manifest)["scenes"]}
    narration = {s["id"]: s for s in load(a.narration)["scenes"]}
    record, segments, his, ref = load(a.record), load(a.segments), load(a.words), load(a.reference_words)
    if [s["id"] for s in record["scenes"]] != [s["id"] for s in segments["scenes"]]:
        raise SystemExit("the record and the segments do not list the same scenes in the same order")
    fps, his_at, ref_at, hits = record.get("fps", 30), 0.0, 0.0, {}
    for mine, theirs in zip(record["scenes"], segments["scenes"]):
        sid, his_len, ref_len = mine["id"], mine["frames"] / fps, theirs["frames"] / fps
        scene = scenes[sid]
        if scene.get("stage"):
            said, read = in_scene(his, his_at, his_len), in_scene(ref, ref_at, ref_len)
            pair = {}
            for i, j, n in difflib.SequenceMatcher(None, [t for t, _ in read], [t for t, _ in said], autojunk=False).get_matching_blocks():
                pair.update({i + k: j + k for k in range(n)})
            starts, line = [], []
            for start in reference_starts(scene, narration[sid]["captions"]):
                first = next((i for i in sorted(pair) if start - 0.25 <= read[i][1] <= start + WINDOW), None)
                if first is None:
                    starts.append(None)
                    line.append(f"{start:.1f}: not heard")
                else:
                    off = said[pair[first]][1] - read[first][1]
                    starts.append(round(max(0.0, start + off), 2))
                    line.append(f"{start:.1f}: {start + off:.1f} ({off:+.1f})")
            worst = max((abs(s - r) for s, r in zip(starts, reference_starts(scene, narration[sid]["captions"])) if s is not None), default=0.0)
            if None in starts:
                verdict = "a sentence was not heard: decide this scene by hand"
            elif worst > a.threshold:
                verdict, hits[sid] = f"REDRAW, {worst:.1f} s out", starts
            else:
                verdict = "within the threshold"
            print(f"{sid}: {'; '.join(line)}  ->  {verdict}")
        his_at, ref_at = his_at + his_len, ref_at + ref_len
    a.out.write_text(json.dumps(hits, indent=1) + "\n", encoding="utf-8")
    print(f"{len(hits)} scene(s) written to {a.out}. Give each a new take number in the manifest before drawing it again.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
