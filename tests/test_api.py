import io

from PIL import Image

from tests.conftest import make_image_bytes, upload


def open_result(response):
    assert response.status_code == 200, response.text
    return Image.open(io.BytesIO(response.content))


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "ImageForge" in response.text


def test_openapi_docs_available(client):
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/docs").status_code == 200


def test_tools_listing(client):
    names = [t["name"] for t in client.get("/api/tools").json()["tools"]]
    assert {"resize", "batch", "favicon", "info"} <= set(names)


def test_resize_endpoint(client, png_bytes):
    response = client.post("/api/resize", files=upload(png_bytes),
                           data={"width": 60, "height": 40})
    assert open_result(response).size == (60, 40)
    assert "sample-resized.png" in response.headers["content-disposition"]


def test_compress_endpoint(client, png_bytes):
    response = client.post("/api/compress", files=upload(png_bytes),
                           data={"quality": 40, "format": "jpg"})
    assert open_result(response).format == "JPEG"
    assert response.headers["content-type"].startswith("image/jpeg")


def test_convert_endpoint_webp(client, png_bytes):
    response = client.post("/api/convert", files=upload(png_bytes),
                           data={"format": "webp"})
    assert open_result(response).format == "WEBP"


def test_crop_endpoint(client, png_bytes):
    response = client.post("/api/crop", files=upload(png_bytes),
                           data={"x": 0, "y": 0, "width": 25, "height": 15})
    assert open_result(response).size == (25, 15)


def test_rotate_endpoint(client, png_bytes):
    response = client.post("/api/rotate", files=upload(png_bytes),
                           data={"angle": 90})
    assert open_result(response).size == (80, 120)


def test_watermark_endpoint(client, png_bytes):
    response = client.post("/api/watermark", files=upload(png_bytes),
                           data={"text": "Preview", "position": "center"})
    assert open_result(response).size == (120, 80)


def test_filter_endpoint_grayscale(client, png_bytes):
    response = client.post("/api/filter", files=upload(png_bytes),
                           data={"name": "grayscale"})
    result = open_result(response).convert("RGB")
    r, g, b = result.getpixel((0, 0))
    assert r == g == b


def test_static_assets_served(client):
    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_jpeg_input_accepted(client):
    data = make_image_bytes("JPEG")
    response = client.post("/api/convert",
                           files=upload(data, "photo.jpg", "image/jpeg"),
                           data={"format": "png"})
    assert open_result(response).format == "PNG"
