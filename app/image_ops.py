"""Core image operations. Pure Pillow, no HTTP knowledge here."""

import io
import json
import os
import zipfile

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from . import config
from .errors import bad_request
from .validation import ensure_dimension, ensure_output_format, ensure_quality


def resize_image(image, width=None, height=None, keep_aspect=True):
    width = ensure_dimension(width, "width")
    height = ensure_dimension(height, "height")
    if width is None and height is None:
        raise bad_request("Give a width, a height, or both.", "missing_size")
    if keep_aspect:
        if width and height:
            result = image.copy()
            result.thumbnail((width, height), Image.Resampling.LANCZOS)
            return result
        ratio = (width / image.width) if width else (height / image.height)
        new_size = (max(1, round(image.width * ratio)),
                    max(1, round(image.height * ratio)))
    else:
        new_size = (width or image.width, height or image.height)
    return image.resize(new_size, Image.Resampling.LANCZOS)
