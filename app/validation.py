"""Upload validation: type, size, corruption and pixel limits."""

import io
import os

from PIL import Image, UnidentifiedImageError

from . import config
from .errors import ImageForgeError, bad_request


def check_upload_meta(filename, content_type, size):
    if size == 0:
        raise bad_request("The uploaded file is empty.", "empty_file")
    if size > config.MAX_UPLOAD_BYTES:
        limit_mb = config.MAX_UPLOAD_BYTES // (1024 * 1024)
        raise ImageForgeError(413, "file_too_large",
                              f"File is too large. The limit is {limit_mb} MB.")
    ext = os.path.splitext(filename or "")[1].lower()
    if ext and ext not in config.ALLOWED_EXTENSIONS:
        raise ImageForgeError(415, "unsupported_file_type",
                              "Only PNG, JPG, WebP, BMP and GIF images are supported.")
    if content_type and not (content_type.startswith("image/")
                             or content_type == "application/octet-stream"):
        raise ImageForgeError(415, "unsupported_file_type",
                              "The uploaded file is not an image.")


def load_image(data):
    """Decode bytes into a detached Pillow image or raise a clear error."""
    try:
        with Image.open(io.BytesIO(data)) as probe:
            fmt = probe.format
            if fmt not in config.ALLOWED_INPUT_FORMATS:
                raise ImageForgeError(
                    415, "unsupported_file_type",
                    f"Image format {fmt or 'unknown'} is not supported. "
                    "Use PNG, JPG, WebP, BMP or GIF.")
            if probe.width * probe.height > config.MAX_PIXELS:
                raise ImageForgeError(
                    413, "image_too_large",
                    "Image dimensions are too large to process safely.")
            frames = getattr(probe, "n_frames", 1)
            probe.seek(0)  # animated images: first frame only
            image = probe.copy()
            image.format = fmt
            image.info["imageforge_frames"] = frames
            return image
    except ImageForgeError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, EOFError):
        raise bad_request("The file could not be read as an image. "
                          "It may be corrupt or not an image at all.",
                          "corrupt_image")


def ensure_output_format(fmt):
    key = (fmt or "png").lower().lstrip(".")
    if key not in config.OUTPUT_FORMATS:
        raise bad_request("Output format must be one of: png, jpg, webp, bmp.",
                          "invalid_format")
    return key


def ensure_quality(quality):
    if quality is None:
        return 85
    if not 1 <= quality <= 100:
        raise bad_request("Quality must be between 1 and 100.", "invalid_quality")
    return quality


def ensure_dimension(value, name):
    if value is None:
        return None
    if not 1 <= value <= config.MAX_DIMENSION:
        raise bad_request(f"{name} must be between 1 and {config.MAX_DIMENSION}.",
                          "invalid_dimension")
    return value
