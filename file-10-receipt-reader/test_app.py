import io

import pytest
from PIL import Image

import ai
import app as web
import images
from receipts import Receipt, problems

GOOD = {"store": "Corner Market", "items": [{"name": "Tea", "amount": "4.50"}, {"name": "Bread", "amount": "3.25"}],
        "tax": "0.62", "total": "8.37"}


def photo(mode="RGB", size=(40, 80), color=0, fmt="PNG", **options):
    out = io.BytesIO()
    Image.new(mode, size, color).save(out, fmt, **options)
    return out.getvalue()


def opened(data):
    return Image.open(io.BytesIO(data))


def test_sideways_photo_is_turned_upright():
    exif = Image.Exif()
    exif[0x0112] = 6
    assert opened(images.prepare(photo(fmt="JPEG", exif=exif))).size == (80, 40)


@pytest.mark.parametrize("data", [photo("RGBA", color=(0, 0, 0, 0)), photo("LA", color=(0, 0)), photo("RGB", transparency=(0, 0, 0))])
def test_transparent_images_get_a_white_background(data):
    assert min(opened(images.prepare(data)).getpixel((5, 5))) > 250


def test_location_data_is_removed():
    exif = Image.Exif()
    exif[0x010F] = "Phone"
    exif.get_ifd(0x8825)[1] = "N"
    assert not opened(images.prepare(photo(fmt="JPEG", exif=exif))).getexif()


def test_large_photo_is_made_smaller():
    assert max(opened(images.prepare(photo(size=(4000, 3000)))).size) == 1600


def test_a_file_that_is_not_an_image_is_refused():
    with pytest.raises(images.BadImage):
        images.prepare(b"not an image")


def test_matching_numbers_pass():
    assert problems(Receipt.model_validate(GOOD)) == []


def test_wrong_total_is_flagged():
    assert "add up to 8.37" in problems(Receipt.model_validate(GOOD | {"total": "8.87"}))[0]


def test_missing_total_is_flagged():
    assert problems(Receipt.model_validate(GOOD | {"total": None}))


def test_unreadable_part_is_flagged():
    assert problems(Receipt.model_validate(GOOD | {"unreadable": ["second price"]}))


@pytest.mark.parametrize("status, text", [(429, "busy"), (401, "error 401")])
def test_ai_errors_show_a_clear_message(monkeypatch, status, text):
    class Reply:
        status_code = status
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(ai.requests, "post", lambda *a, **k: Reply())
    page = web.app.test_client().post("/", data={"photo": (io.BytesIO(photo()), "r.png")})
    assert page.status_code == 502 and text in page.text


def test_text_from_a_receipt_cannot_run_as_code(monkeypatch):
    monkeypatch.setattr(ai, "read_receipt", lambda _: Receipt.model_validate(GOOD | {"store": "<script>x</script>"}))
    page = web.app.test_client().post("/", data={"photo": (io.BytesIO(photo()), "r.png")})
    assert "<script>x" not in page.text and "&lt;script&gt;" in page.text
