# ImageForge

Advanced image toolkit API with a simple web interface, built with
**FastAPI** and **Pillow**. Upload an image, pick a tool, download the
result. Everything is processed in memory; uploaded files are never
stored on disk.

Built as part of a 30-day portfolio challenge, Nov–Dec 2026.

## Features

- **Resize** by width and/or height, keeping aspect ratio or stretching
- **Compress** with a quality setting and optional max width
- **Convert** between PNG, JPG, WebP and BMP
- **Crop** to an exact box, with bounds checking
- **Rotate and flip** (any angle, horizontal / vertical / both)
- **Watermark** text in five positions with adjustable opacity and size
- **Filters**: grayscale, sepia, blur, sharpen, brightness, contrast
- **Batch processing**: up to 20 images in one request, results as a zip
  with a `report.json` that lists processed and failed files
- **Image info**: dimensions, format, mode, alpha, size and EXIF data
- **Favicon generator**: PNG icons from 16x16 to 512x512, a multi-size
  `favicon.ico`, a web manifest and setup notes, all in one zip
- **Upload validation**: file type, size limit, corrupt-file and
  oversized-dimension checks with clear JSON errors
- **Web UI** at `/` (plain HTML/CSS/JS, no build step) and interactive
  OpenAPI docs at `/docs`

Input formats: PNG, JPG, WebP, BMP, GIF (first frame). Output formats:
PNG, JPG, WebP, BMP.

## Setup

Requires Python 3.11 or newer.

```bash
git clone https://github.com/AwaisSabit/imageforge-fastapi.git
cd imageforge-fastapi
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

Then open <http://127.0.0.1:8000> for the web interface, or
<http://127.0.0.1:8000/docs> for the interactive API documentation.
Health check: <http://127.0.0.1:8000/health>.

## API endpoints

All image endpoints accept `multipart/form-data` with a `file` field
(`files` for batch) plus the options below. Successful image calls
return the processed file as a download. Errors return JSON like
`{"error": {"code": "corrupt_image", "message": "..."}}`.

| Method | Path | Options |
| --- | --- | --- |
| GET | `/` | Web interface |
| GET | `/health`, `/api/health` | Service status |
| GET | `/api/tools` | Tool list and current limits |
| POST | `/api/resize` | `width`, `height`, `keep_aspect`, `format`, `quality` |
| POST | `/api/compress` | `quality`, `format`, `max_width` |
| POST | `/api/convert` | `format` (png/jpg/webp/bmp), `quality` |
| POST | `/api/crop` | `x`, `y`, `width`, `height`, `format`, `quality` |
| POST | `/api/rotate` | `angle`, `flip` (none/horizontal/vertical/both), `format`, `quality` |
| POST | `/api/watermark` | `text`, `position`, `opacity`, `font_size`, `format`, `quality` |
| POST | `/api/filter` | `name`, `amount`, `format`, `quality` |
| POST | `/api/batch` | `files` (multiple), `operation`, plus that operation's options |
| POST | `/api/info` | Returns JSON metadata and EXIF |
| POST | `/api/favicon` | `include_ico`; returns the favicon zip |

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/resize \
  -F file=@photo.jpg -F width=800 -F format=webp \
  -o photo-resized.webp
```

More examples live in `examples/curl_examples.sh`.

## Configuration

| Environment variable | Default | Meaning |
| --- | --- | --- |
| `IMAGEFORGE_MAX_UPLOAD_MB` | `10` | Per-file upload limit |
| `IMAGEFORGE_MAX_BATCH_FILES` | `20` | Files per batch request |
| `IMAGEFORGE_MAX_PIXELS` | `40000000` | Decompression safety limit |

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

The suite covers every operation, the API endpoints, validation
errors, batch zips, favicon packs and EXIF reading.

## Project layout

```text
app/
  main.py        FastAPI routes and error handling
  image_ops.py   Pure Pillow operations (resize, crop, filters, ...)
  validation.py  Upload type/size/corruption checks
  config.py      Limits and format tables
  errors.py      Shared error type
  ui.py          Web page shell
  static/        CSS and JavaScript for the web page
tests/           pytest suite (core ops, API, validation, batch)
examples/        curl examples for every endpoint
```

## Honest limits

- Animated GIF/WebP input uses the first frame only; animation is not
  preserved.
- EXIF output depends on what the source file actually contains; many
  images (especially PNGs and screenshots) carry no EXIF at all.
- Watermarks use Pillow's built-in font, so styling options are basic.
- JPG and BMP have no transparency; transparent areas become white.
- Processing is synchronous and in memory, which suits a teaching and
  small-tool deployment, not very large files or heavy traffic.
- The web interface was verified through API tests and a local server
  check; no browser visual check was done.

## Licence

MIT. See `LICENSE`.
