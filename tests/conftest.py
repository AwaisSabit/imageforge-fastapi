import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


def make_image_bytes(fmt="PNG", size=(120, 80), color=(200, 60, 40), mode="RGB"):
    image = Image.new(mode, size, color)
    buffer = io.BytesIO()
    image.save(buffer, fmt)
    return buffer.getvalue()


def upload(data=None, name="sample.png", content_type="image/png"):
    return {"file": (name, data if data is not None else make_image_bytes(),
                     content_type)}


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def png_bytes():
    return make_image_bytes()


@pytest.fixture
def sample_image():
    return Image.new("RGB", (120, 80), (200, 60, 40))
