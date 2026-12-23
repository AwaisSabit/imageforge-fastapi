import io
import json
import zipfile

from tests.conftest import make_image_bytes, upload


def zip_names(response):
    assert response.status_code == 200, response.text
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        return archive.namelist(), archive


def test_info_endpoint(client, png_bytes):
    response = client.post("/api/info", files=upload(png_bytes))
    data = response.json()
    assert response.status_code == 200
    assert data["width"] == 120 and data["height"] == 80
    assert data["format"] == "PNG"
    assert data["file_size_bytes"] == len(png_bytes)
    assert isinstance(data["exif"], dict)


def test_info_reads_exif_when_present(client):
    from PIL import Image
    image = Image.new("RGB", (60, 40), (10, 20, 30))
    exif = image.getexif()
    exif[271] = "Sample Camera"  # Make tag
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", exif=exif)
    response = client.post(
        "/api/info",
        files=upload(buffer.getvalue(), "photo.jpg", "image/jpeg"))
    assert response.json()["exif"].get("Make") == "Sample Camera"


def test_favicon_pack_contents(client, png_bytes):
    response = client.post("/api/favicon", files=upload(png_bytes))
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = archive.namelist()
    assert response.status_code == 200
    assert "favicon.ico" in names
    assert "favicon-16x16.png" in names
    assert "favicon-512x512.png" in names
    assert "site.webmanifest" in names


def test_favicon_without_ico(client, png_bytes):
    response = client.post("/api/favicon", files=upload(png_bytes),
                           data={"include_ico": "false"})
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        assert "favicon.ico" not in archive.namelist()


def test_batch_convert_zip(client):
    files = [("files", ("a.png", make_image_bytes(), "image/png")),
             ("files", ("b.png", make_image_bytes(color=(0, 128, 0)),
                        "image/png"))]
    response = client.post("/api/batch", files=files,
                           data={"operation": "convert", "format": "jpg"})
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = archive.namelist()
        report = json.loads(archive.read("report.json"))
    assert response.status_code == 200
    assert "a-convert.jpg" in names and "b-convert.jpg" in names
    assert len(report["processed"]) == 2 and report["failed"] == []


def test_batch_resize_applies_to_all(client):
    files = [("files", ("a.png", make_image_bytes(), "image/png"))]
    response = client.post("/api/batch", files=files,
                           data={"operation": "resize", "width": 30})
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        payload = archive.read("a-resize.png")
    from PIL import Image
    assert Image.open(io.BytesIO(payload)).size == (30, 20)


def test_batch_skips_corrupt_and_reports_it(client):
    files = [("files", ("good.png", make_image_bytes(), "image/png")),
             ("files", ("bad.png", b"junk", "image/png"))]
    response = client.post("/api/batch", files=files,
                           data={"operation": "convert", "format": "png"})
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        report = json.loads(archive.read("report.json"))
    assert response.status_code == 200
    assert len(report["processed"]) == 1
    assert report["failed"][0]["source"] == "bad.png"


def test_batch_all_corrupt_is_an_error(client):
    files = [("files", ("bad.png", b"junk", "image/png"))]
    response = client.post("/api/batch", files=files,
                           data={"operation": "convert"})
    assert response.status_code == 400


def test_batch_unknown_operation_rejected(client):
    files = [("files", ("a.png", make_image_bytes(), "image/png"))]
    response = client.post("/api/batch", files=files,
                           data={"operation": "explode"})
    assert response.status_code == 400


def test_batch_duplicate_names_are_deduped(client):
    files = [("files", ("same.png", make_image_bytes(), "image/png")),
             ("files", ("same.png", make_image_bytes(), "image/png"))]
    response = client.post("/api/batch", files=files,
                           data={"operation": "convert", "format": "png"})
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = [n for n in archive.namelist() if n.endswith(".png")]
    assert len(names) == 2 and len(set(names)) == 2
