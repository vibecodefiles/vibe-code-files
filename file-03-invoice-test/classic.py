"""Reads a file with Tesseract, on your own computer, and counts which known values it found."""
import json
import re
import sys
from pathlib import Path

import pytesseract
from PIL import Image, ImageOps


def read(path):
    with Image.open(path) as img:
        return pytesseract.image_to_string(ImageOps.exif_transpose(img).convert("L"), config="--psm 6")


def compare(text, expected):
    """Looks for each value as a whole word, so 6.21 does not count as 16.21."""
    clean = " ".join(text.split())
    return {name: bool(re.search(rf"(?<![\w.]){re.escape(value)}(?![\w.]*\d)", clean)) for name, value in expected.items()}


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "samples")
    expected = json.loads((folder / "expected.json").read_text("utf-8"))
    for name, values in expected.items():
        result = compare(read(folder / name), values)
        missed = ", ".join(k for k, ok in result.items() if not ok) or "none"
        print(f"{name:<12} {sum(result.values())} of {len(result)} values correct   missed: {missed}")
