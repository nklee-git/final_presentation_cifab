"""Verify and normalize exactly the two supplied demo recordings.

Run from the repository: python tools/prepare_demo_media.py
If the source is a 7z archive, 7-Zip (7z/7zz/7za) must be installed.
Never extract archive paths into the working tree; stream only the expected MP4.
"""
from pathlib import Path
import hashlib
import shutil
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "assets" / "video"
FILES = (
    ("fab-agent-ai.mp4", "시연영상1.7z", "시연영상1.mp4",
     "48147f338dc7470f5cd02afe3c527ae3e780a562db1dd7096498bf4ca8ec317e", 50948290),
    ("fab-timize.mp4", "시연영상2.mp4", None,
     "366fcfd6337bc0e60982354d6e3f4cd190c60d0b253d3dbe4655e8e4fd58cc4a", 12082531),
)

def verify(path, expected, size):
    if not path.is_file() or path.stat().st_size != size:
        raise SystemExit(f"Missing or wrong size: {path.name}")
    with path.open("rb") as f:
        if f.read(8)[4:8] != b"ftyp":
            raise SystemExit(f"Invalid MP4 header: {path.name}")
        f.seek(0)
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if actual != expected:
        raise SystemExit(f"SHA-256 mismatch: {path.name}: {actual}")
    print(f"PASS {path.name}: {size} bytes sha256={actual}")

def extract(archive, member_name, output):
    seven = next((p for x in ("7z", "7zz", "7za") if (p := shutil.which(x))), None)
    if not seven:
        raise SystemExit("7-Zip not found; install 7z or extract the expected MP4 first.")
    result = subprocess.run([seven, "l", "-slt", "-ba", str(archive)],
                            check=True, capture_output=True, text=True, encoding="utf-8", errors="strict")
    names = [line[7:] for line in result.stdout.splitlines() if line.startswith("Path = ")]
    videos = [name for name in names if name.lower().endswith(".mp4")]
    if len(videos) != 1 or videos[0].replace(chr(92), "/").split("/")[-1] != member_name:
        raise SystemExit(f"Archive does not contain exactly the expected MP4: {videos!r}")
    # Stream the one exact member; never trust archive paths as filesystem paths.
    with output.open("wb") as f:
        subprocess.run([seven, "x", "-so", "-spd", str(archive), videos[0]],
                       stdout=f, check=True)

def main(check_only=False):
    TARGET.mkdir(parents=True, exist_ok=True)
    # Verify all staged outputs before replacing or deleting any originals.
    with tempfile.TemporaryDirectory(dir=TARGET) as temp:
        staged = []
        for name, source_name, member, digest, size in FILES:
            dst, src = TARGET / name, ROOT / source_name
            if dst.exists():
                verify(dst, digest, size)
                if src.exists() and not check_only:
                    tmp = Path(temp) / name
                    if member:
                        extract(src, member, tmp)
                    else:
                        shutil.copyfile(src, tmp)
                    verify(tmp, digest, size)
                staged.append((dst, None, src))
            elif check_only:
                raise SystemExit(f"Missing canonical demo: {dst}")
            else:
                if not src.is_file():
                    raise SystemExit(f"Missing source: {src}")
                tmp = Path(temp) / name
                if member:
                    extract(src, member, tmp)
                else:
                    shutil.copyfile(src, tmp)
                verify(tmp, digest, size)
                staged.append((dst, tmp, src))
        if not check_only:
            for dst, tmp, src in staged:
                if tmp is not None:
                    tmp.replace(dst)
                if src.exists():
                    src.unlink()
    print("PASS: both original recordings verified; canonical paths ready.")

if __name__ == "__main__":
    main(check_only="--check" in sys.argv)
