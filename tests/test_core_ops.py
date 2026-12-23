import io

import pytest
from PIL import Image

from app import image_ops
from app.errors import ImageForgeError


def test_resize_both_dimensions(sample_image):
    assert image_ops.resize_image(sample_image, 60, 40).size == (60, 40)


def test_resize_width_keeps_aspect(sample_image):
    assert image_ops.resize_image(sample_image, width=60).size == (60, 40)


def test_resize_height_keeps_aspect(sample_image):
    assert image_ops.resize_image(sample_image, height=20).size == (30, 20)


def test_resize_without_aspect_stretches(sample_image):
    result = image_ops.resize_image(sample_image, 50, 50, keep_aspect=False)
    assert result.size == (50, 50)


def test_resize_needs_a_dimension(sample_image):
    with pytest.raises(ImageForgeError):
        image_ops.resize_image(sample_image)


def test_resize_rejects_zero(sample_image):
    with pytest.raises(ImageForgeError):
        image_ops.resize_image(sample_image, width=0)


@pytest.mark.parametrize("fmt,pil_format", [
    ("png", "PNG"), ("jpg", "JPEG"), ("webp", "WEBP"), ("bmp", "BMP")])
def test_convert_formats(sample_image, fmt, pil_format):
    payload = image_ops.convert_image(sample_image, fmt=fmt)
    with Image.open(io.BytesIO(payload)) as result:
        assert result.format == pil_format


def test_compress_lower_quality_is_smaller():
    noisy = Image.effect_noise((300, 300), 80).convert("RGB")
    high = image_ops.compress_image(noisy, quality=95)
    low = image_ops.compress_image(noisy, quality=10)
    assert len(low) < len(high)


def test_convert_rejects_unknown_format(sample_image):
    with pytest.raises(ImageForgeError):
        image_ops.convert_image(sample_image, fmt="tiff")


def test_jpg_flattens_transparency():
    rgba = Image.new("RGBA", (40, 40), (255, 0, 0, 0))
    payload = image_ops.encode_image(rgba, "jpg")
    with Image.open(io.BytesIO(payload)) as result:
        assert result.mode == "RGB"


def test_crop_exact_box(sample_image):
    assert image_ops.crop_image(sample_image, 10, 5, 30, 20).size == (30, 20)


def test_crop_outside_image_rejected(sample_image):
    with pytest.raises(ImageForgeError):
        image_ops.crop_image(sample_image, 100, 0, 30, 20)


def test_rotate_quarter_turn_swaps_sides(sample_image):
    assert image_ops.rotate_flip_image(sample_image, 90).size == (80, 120)


def test_flip_horizontal_keeps_size(sample_image):
    result = image_ops.rotate_flip_image(sample_image, 0, "horizontal")
    assert result.size == (120, 80)


def test_rotate_rejects_bad_flip(sample_image):
    with pytest.raises(ImageForgeError):
        image_ops.rotate_flip_image(sample_image, 0, "diagonal")


def test_watermark_changes_pixels(sample_image):
    result = image_ops.watermark_image(sample_image, "Sample", font_size=20)
    assert result.size == sample_image.size
    assert result.convert("RGB").tobytes() != sample_image.tobytes()


def test_watermark_rejects_empty_text(sample_image):
    with pytest.raises(ImageForgeError):
        image_ops.watermark_image(sample_image, "   ")


@pytest.mark.parametrize("name", image_ops.FILTERS)
def test_every_filter_runs(sample_image, name):
    result = image_ops.apply_filter(sample_image, name)
    assert result.size == sample_image.size


def test_grayscale_pixels_have_equal_channels(sample_image):
    result = image_ops.apply_filter(sample_image, "grayscale")
    r, g, b = result.getpixel((0, 0))
    assert r == g == b


def test_brightness_amount_applies(sample_image):
    dark = image_ops.apply_filter(sample_image, "brightness", 0.5)
    assert dark.getpixel((0, 0))[0] < sample_image.getpixel((0, 0))[0]


def test_unknown_filter_rejected(sample_image):
    with pytest.raises(ImageForgeError):
        image_ops.apply_filter(sample_image, "oil-painting")
