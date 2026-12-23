"""Runtime limits and format tables for ImageForge."""

import os

MAX_UPLOAD_BYTES = int(os.environ.get("IMAGEFORGE_MAX_UPLOAD_MB", "10")) * 1024 * 1024
MAX_BATCH_FILES = int(os.environ.get("IMAGEFORGE_MAX_BATCH_FILES", "20"))
MAX_PIXELS = int(os.environ.get("IMAGEFORGE_MAX_PIXELS", "40000000"))
MAX_DIMENSION = 12000

ALLOWED_INPUT_FORMATS = {"PNG", "JPEG", "WEBP", "BMP", "GIF"}
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}

# Public format name -> (Pillow format, media type, file extension)
OUTPUT_FORMATS = {
    "png": ("PNG", "image/png", "png"),
    "jpg": ("JPEG", "image/jpeg", "jpg"),
    "jpeg": ("JPEG", "image/jpeg", "jpg"),
    "webp": ("WEBP", "image/webp", "webp"),
    "bmp": ("BMP", "image/bmp", "bmp"),
}
