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


def _flatten(image, background=(255, 255, 255)):
    """Drop transparency onto a solid background for JPG/BMP output."""
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        base = Image.new("RGB", rgba.size, background)
        base.paste(rgba, mask=rgba.split()[3])
        return base
    return image.convert("RGB")


def encode_image(image, fmt="png", quality=85):
    """Encode a Pillow image to bytes in the requested output format."""
    fmt = ensure_output_format(fmt)
    quality = ensure_quality(quality)
    pil_format, _media, _ext = config.OUTPUT_FORMATS[fmt]
    buffer = io.BytesIO()
    if pil_format == "JPEG":
        _flatten(image).save(buffer, "JPEG", quality=quality, optimize=True)
    elif pil_format == "WEBP":
        image.save(buffer, "WEBP", quality=quality, method=4)
    elif pil_format == "BMP":
        _flatten(image).save(buffer, "BMP")
    else:
        image.save(buffer, "PNG", optimize=True)
    return buffer.getvalue()


def compress_image(image, quality=80, fmt="jpg"):
    return encode_image(image, fmt=fmt, quality=quality)


def convert_image(image, fmt="png", quality=85):
    return encode_image(image, fmt=fmt, quality=quality)


def output_filename(original_name, suffix, fmt):
    stem = os.path.splitext(os.path.basename(original_name or "image"))[0] or "image"
    ext = config.OUTPUT_FORMATS[ensure_output_format(fmt)][2]
    return f"{stem}-{suffix}.{ext}"


def media_type_for(fmt):
    return config.OUTPUT_FORMATS[ensure_output_format(fmt)][1]


def crop_image(image, x, y, width, height):
    if x < 0 or y < 0:
        raise bad_request("Crop x and y must be zero or greater.", "invalid_crop")
    if width < 1 or height < 1:
        raise bad_request("Crop width and height must be at least 1.", "invalid_crop")
    if x + width > image.width or y + height > image.height:
        raise bad_request(
            f"Crop box goes outside the image ({image.width}x{image.height}).",
            "invalid_crop")
    return image.crop((x, y, x + width, y + height))


def rotate_flip_image(image, angle=0, flip="none"):
    flip = (flip or "none").lower()
    if flip not in ("none", "horizontal", "vertical", "both"):
        raise bad_request("Flip must be none, horizontal, vertical or both.",
                          "invalid_flip")
    if not -360 <= angle <= 360:
        raise bad_request("Angle must be between -360 and 360 degrees.",
                          "invalid_angle")
    result = image
    if flip in ("horizontal", "both"):
        result = ImageOps.mirror(result)
    if flip in ("vertical", "both"):
        result = ImageOps.flip(result)
    if angle:
        result = result.rotate(angle, expand=True,
                               resample=Image.Resampling.BICUBIC)
    return result


WATERMARK_POSITIONS = ("top-left", "top-right", "bottom-left",
                       "bottom-right", "center")


def watermark_image(image, text, position="bottom-right", opacity=60,
                    font_size=None):
    text = (text or "").strip()
    if not text:
        raise bad_request("Watermark text must not be empty.", "missing_text")
    if len(text) > 120:
        raise bad_request("Watermark text is too long (120 characters max).",
                          "text_too_long")
    if position not in WATERMARK_POSITIONS:
        raise bad_request("Position must be one of: "
                          + ", ".join(WATERMARK_POSITIONS) + ".",
                          "invalid_position")
    if not 0 <= opacity <= 100:
        raise bad_request("Opacity must be between 0 and 100.", "invalid_opacity")
    base = image.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    size = font_size or max(14, min(base.width, base.height) // 12)
    if not 8 <= size <= 400:
        raise bad_request("Font size must be between 8 and 400.", "invalid_font_size")
    try:
        font = ImageFont.load_default(size=size)
    except TypeError:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    margin = max(8, size // 2)
    spots = {
        "top-left": (margin, margin),
        "top-right": (base.width - text_w - margin, margin),
        "bottom-left": (margin, base.height - text_h - margin),
        "bottom-right": (base.width - text_w - margin,
                         base.height - text_h - margin),
        "center": ((base.width - text_w) // 2, (base.height - text_h) // 2),
    }
    x, y = spots[position]
    alpha = round(255 * opacity / 100)
    draw.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0, alpha))
    draw.text((x, y), text, font=font, fill=(255, 255, 255, alpha))
    return Image.alpha_composite(base, overlay)


FILTERS = ("grayscale", "sepia", "blur", "sharpen", "brightness", "contrast")


def apply_filter(image, name, amount=None):
    name = (name or "").lower()
    if name not in FILTERS:
        raise bad_request("Filter must be one of: " + ", ".join(FILTERS) + ".",
                          "invalid_filter")
    if name == "grayscale":
        return ImageOps.grayscale(image.convert("RGB")).convert("RGB")
    if name == "sepia":
        gray = ImageOps.grayscale(image.convert("RGB"))
        return ImageOps.colorize(gray, black=(43, 30, 18), white=(255, 240, 214))
    if name == "blur":
        radius = 2.0 if amount is None else amount
        if not 0.1 <= radius <= 50:
            raise bad_request("Blur amount must be between 0.1 and 50.",
                              "invalid_amount")
        return image.filter(ImageFilter.GaussianBlur(radius))
    if name == "sharpen":
        return image.filter(ImageFilter.UnsharpMask(radius=2, percent=160,
                                                    threshold=2))
    factor = 1.2 if amount is None else amount
    if not 0 <= factor <= 3:
        raise bad_request("Amount must be between 0 and 3 for this filter.",
                          "invalid_amount")
    enhancer = (ImageEnhance.Brightness if name == "brightness"
                else ImageEnhance.Contrast)
    return enhancer(image.convert("RGB")).enhance(factor)


def _clean_exif_value(value):
    if isinstance(value, bytes):
        return value.decode("utf-8", "ignore").strip("\x00 ") or None
    if isinstance(value, (tuple, list)):
        return [_clean_exif_value(v) for v in value]
    if isinstance(value, (int, float, str)):
        return value
    return str(value)


def image_info(image, filename=None, file_size=None):
    from PIL import ExifTags
    exif = {}
    try:
        raw = image.getexif()
        for tag_id, value in raw.items():
            cleaned = _clean_exif_value(value)
            if cleaned is not None:
                exif[ExifTags.TAGS.get(tag_id, str(tag_id))] = cleaned
    except Exception:
        exif = {}
    frames = image.info.get("imageforge_frames", 1)
    return {
        "filename": filename,
        "format": image.format,
        "width": image.width,
        "height": image.height,
        "mode": image.mode,
        "has_alpha": image.mode in ("RGBA", "LA")
                     or "transparency" in image.info,
        "file_size_bytes": file_size,
        "animated": bool(frames and frames > 1),
        "frames": frames,
        "dpi": list(image.info["dpi"]) if "dpi" in image.info else None,
        "exif": exif,
    }


FAVICON_SIZES = (16, 32, 48, 64, 128, 180, 192, 512)


def _square(image):
    side = min(image.width, image.height)
    left = (image.width - side) // 2
    top = (image.height - side) // 2
    return image.crop((left, top, left + side, top + side))


def favicon_zip(image, include_ico=True):
    square = _square(image.convert("RGBA"))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for size in FAVICON_SIZES:
            icon = square.resize((size, size), Image.Resampling.LANCZOS)
            png = io.BytesIO()
            icon.save(png, "PNG", optimize=True)
            archive.writestr(f"favicon-{size}x{size}.png", png.getvalue())
        if include_ico:
            ico = io.BytesIO()
            square.resize((256, 256), Image.Resampling.LANCZOS).save(
                ico, "ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
            archive.writestr("favicon.ico", ico.getvalue())
        manifest = {
            "name": "My Website",
            "short_name": "My Website",
            "icons": [
                {"src": f"favicon-{s}x{s}.png", "sizes": f"{s}x{s}",
                 "type": "image/png"}
                for s in (192, 512)
            ],
            "display": "standalone",
        }
        archive.writestr("site.webmanifest", json.dumps(manifest, indent=2))
        archive.writestr(
            "README.txt",
            "Add these files to your website root and link them in your HTML:\n"
            '<link rel="icon" href="/favicon.ico" sizes="any">\n'
            '<link rel="icon" type="image/png" sizes="32x32" '
            'href="/favicon-32x32.png">\n'
            '<link rel="apple-touch-icon" sizes="180x180" '
            'href="/favicon-180x180.png">\n'
            '<link rel="manifest" href="/site.webmanifest">\n')
    return buffer.getvalue()


BATCH_OPERATIONS = ("resize", "compress", "convert", "grayscale", "sepia",
                    "blur", "sharpen", "rotate")


def _batch_one(image, operation, params):
    if operation == "resize":
        return resize_image(image, params.get("width"), params.get("height"),
                            params.get("keep_aspect", True))
    if operation in ("compress", "convert"):
        return image
    if operation == "rotate":
        return rotate_flip_image(image, params.get("angle", 90),
                                 params.get("flip", "none"))
    return apply_filter(image, operation, params.get("amount"))


def batch_process(files, operation, params=None):
    """files is a list of (filename, image). Returns (zip_bytes, report)."""
    from .validation import load_image  # local import avoids a cycle
    params = params or {}
    operation = (operation or "").lower()
    if operation not in BATCH_OPERATIONS:
        raise bad_request("Batch operation must be one of: "
                          + ", ".join(BATCH_OPERATIONS) + ".",
                          "invalid_operation")
    fmt = ensure_output_format(params.get("format") or "png")
    quality = ensure_quality(params.get("quality"))
    buffer = io.BytesIO()
    report = {"operation": operation, "processed": [], "failed": []}
    used_names = set()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for filename, data in files:
            try:
                image = load_image(data)
                result = _batch_one(image, operation, params)
                payload = encode_image(result, fmt=fmt, quality=quality)
                name = output_filename(filename, operation, fmt)
                stem, ext = os.path.splitext(name)
                counter = 2
                while name in used_names:
                    name = f"{stem}-{counter}{ext}"
                    counter += 1
                used_names.add(name)
                archive.writestr(name, payload)
                report["processed"].append(
                    {"source": filename, "output": name,
                     "bytes": len(payload)})
            except Exception as exc:  # keep going, report per file
                message = getattr(exc, "message", str(exc))
                report["failed"].append({"source": filename, "error": message})
        archive.writestr("report.json", json.dumps(report, indent=2))
    if not report["processed"]:
        raise bad_request("No image in the batch could be processed. "
                          "Check the files and try again.", "batch_failed")
    return buffer.getvalue(), report
