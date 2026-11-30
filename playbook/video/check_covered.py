"""Read every frame of a clip and fail if any part of a covered string can be read in it.

    python3 check_covered.py CLIP STRING                 the covered clip: fails if any part is read
    python3 check_covered.py CLIP STRING --expect-found  the control: fails unless it IS read
    add --light for a page of dark text on a light ground

PLAYBOOK.md step 6, "Covering a secret": cover it for its whole time on screen, then check by OCR
over every frame and by eye at both edges of the cover. This is the OCR half. "Part of the string"
is any run of five of its characters, so a cover that slips by a few characters is still caught.

Run the control first, on the uncovered take cropped the same way. A check that finds nothing
proves something only if the same reader, on the same kind of picture, can find the string when
it is there. Record both counts. A control that reads the string in few of its frames is a weak
reader: enlarge the crop before trusting a clean result.

Each frame is enlarged twice, and inverted unless --light is given (wallet pages are light text
on dark), then read by tesseract in sparse-text mode. Needs ffmpeg and tesseract on the PATH.

The frames go to a temporary folder that is removed when the check ends: a clip of a few hundred
frames is hundreds of megabytes, and a temporary folder with a quota fills in a few runs. If the
check stops before it has read the frames, it has shown nothing either way; it exits non-zero.
"""
import concurrent.futures
import pathlib
import subprocess
import sys
import tempfile

PART = 5  # characters; any run of this many is a find


def main(argv: list[str]) -> int:
    flags = {a for a in argv if a.startswith("--")}
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 2 or flags - {"--expect-found", "--light"}:
        print(__doc__.split("\n\n")[1])
        return 2
    clip, secret = args
    if len(secret) < PART:
        print(f"the string must be at least {PART} characters")
        return 2
    parts = {secret[i:i + PART].lower() for i in range(len(secret) - PART + 1)}
    look = "scale=iw*2:-1:flags=lanczos" + ("" if "--light" in flags else ",negate")

    def read(frame: pathlib.Path):
        text = subprocess.run(["tesseract", str(frame), "-", "--psm", "11"], capture_output=True, text=True).stdout
        squeezed = "".join(text.split()).lower()
        return frame.stem, sorted(p for p in parts if p in squeezed), len(squeezed)

    with tempfile.TemporaryDirectory() as scratch:
        tmp = pathlib.Path(scratch)
        subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-vf", look, str(tmp / "%05d.png")], check=True)
        frames = sorted(tmp.glob("*.png"))
        if not frames:
            print("no frame was read; this is not a pass")
            return 1
        with concurrent.futures.ThreadPoolExecutor(10) as pool:
            results = list(pool.map(read, frames))
    hits = [(n, found) for n, found, _ in results if found]
    empty = sum(1 for _, _, size in results if size == 0)
    print(f"{len(frames)} frames read, {empty} with no text at all, {len(hits)} with part of the string")
    if "--expect-found" in flags:
        if not hits:
            print("control failed: the reader never saw the string in the uncovered take")
        return 0 if hits else 1
    # the frame numbers are printed, never the characters that were read: this output gets saved
    if hits:
        print("frames with part of the string:", ", ".join(n for n, _ in hits[:20]) + (" …" if len(hits) > 20 else ""))
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
