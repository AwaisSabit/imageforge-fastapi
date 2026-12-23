from app import config
from tests.conftest import make_image_bytes, upload


def test_corrupt_image_rejected(client):
    response = client.post("/api/resize",
                           files=upload(b"this is not an image"),
                           data={"width": 10})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "corrupt_image"


def test_text_file_rejected_by_type(client):
    response = client.post(
        "/api/convert",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        data={"format": "png"})
    assert response.status_code == 415


def test_empty_file_rejected(client):
    response = client.post("/api/convert", files=upload(b""),
                           data={"format": "png"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "empty_file"


def test_oversized_file_rejected(client, png_bytes, monkeypatch):
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 10)
    response = client.post("/api/convert", files=upload(png_bytes),
                           data={"format": "png"})
    assert response.status_code == 413


def test_bad_output_format_rejected(client, png_bytes):
    response = client.post("/api/convert", files=upload(png_bytes),
                           data={"format": "tiff"})
    assert response.status_code == 400


def test_bad_quality_rejected(client, png_bytes):
    response = client.post("/api/compress", files=upload(png_bytes),
                           data={"quality": 500})
    assert response.status_code == 400


def test_crop_outside_rejected(client, png_bytes):
    response = client.post("/api/crop", files=upload(png_bytes),
                           data={"x": 500, "y": 0, "width": 10, "height": 10})
    assert response.status_code == 400


def test_missing_file_is_422_with_error_shape(client):
    response = client.post("/api/resize", data={"width": 10})
    assert response.status_code == 422
    assert "error" in response.json()


def test_watermark_empty_text_rejected(client, png_bytes):
    response = client.post("/api/watermark", files=upload(png_bytes),
                           data={"text": ""})
    assert response.status_code in (400, 422)


def test_unknown_filter_rejected(client, png_bytes):
    response = client.post("/api/filter", files=upload(png_bytes),
                           data={"name": "sparkles"})
    assert response.status_code == 400


def test_gif_input_uses_first_frame(client):
    data = make_image_bytes("GIF")
    response = client.post("/api/convert",
                           files=upload(data, "anim.gif", "image/gif"),
                           data={"format": "png"})
    assert response.status_code == 200
