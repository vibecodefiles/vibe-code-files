"""Cleans a photo in memory before it goes to the AI. Nothing is saved to disk."""
import io

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIDE = 1600
MAX_PIXELS = 50_000_000
FORMATS = ["JPEG", "PNG", "WEBP"]


class BadImage(Exception):
    """The message is safe to show to the user."""


def prepare(data: bytes) -> bytes:
    try:
        with Image.open(io.BytesIO(data), formats=FORMATS) as img:
            if img.width * img.height > MAX_PIXELS:
                raise BadImage("This image is too large. Please use a smaller photo.")
            img = ImageOps.exif_transpose(img)  # turns sideways phone photos upright

            if img.has_transparency_data:  # puts transparent images on white, not black
                img = img.convert("RGBA")
                white = Image.new("RGBA", img.size, "white")
                img = Image.alpha_composite(white, img)

            img = img.convert("RGB")
            img.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)

            clean = Image.new("RGB", img.size)  # a new image leaves location data behind
            clean.paste(img)
            out = io.BytesIO()
            clean.save(out, "JPEG", quality=90)
            return out.getvalue()
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as err:
        raise BadImage("This file could not be opened. Please use a JPEG, PNG, or WebP photo.") from err
