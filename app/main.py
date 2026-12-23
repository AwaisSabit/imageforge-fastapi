"""ImageForge HTTP API. Run with: uvicorn app.main:app --reload"""

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response

from . import __version__, config, image_ops
from .errors import ImageForgeError
from .validation import check_upload_meta, load_image

app = FastAPI(
    title="ImageForge",
    version=__version__,
    description="Resize, compress, convert, crop, rotate, watermark, "
                "filter and batch-process images.",
)


@app.exception_handler(ImageForgeError)
async def imageforge_error_handler(request, exc):
    return JSONResponse(status_code=exc.status_code, content={
        "error": {"code": exc.code, "message": exc.message}})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc):
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(p) for p in first.get("loc", []) if p != "body")
    message = first.get("msg", "Invalid request.")
    return JSONResponse(status_code=422, content={"error": {
        "code": "validation_error",
        "message": f"{field}: {message}" if field else message}})


async def read_image(upload):
    data = await upload.read(config.MAX_UPLOAD_BYTES + 1)
    check_upload_meta(upload.filename, upload.content_type, len(data))
    return load_image(data), data


def image_response(payload, filename, fmt):
    return Response(content=payload, media_type=image_ops.media_type_for(fmt),
                    headers={"Content-Disposition":
                             f'attachment; filename="{filename}"'})


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "service": "ImageForge", "version": __version__}


@app.get("/api/health", tags=["system"])
def api_health():
    return health()


@app.get("/api/tools", tags=["system"])
def tools():
    return {"tools": [
        {"name": "resize", "endpoint": "/api/resize"},
        {"name": "compress", "endpoint": "/api/compress"},
        {"name": "convert", "endpoint": "/api/convert"},
        {"name": "crop", "endpoint": "/api/crop"},
        {"name": "rotate", "endpoint": "/api/rotate"},
        {"name": "watermark", "endpoint": "/api/watermark"},
        {"name": "filter", "endpoint": "/api/filter",
         "filters": list(image_ops.FILTERS)},
        {"name": "batch", "endpoint": "/api/batch",
         "operations": list(image_ops.BATCH_OPERATIONS)},
        {"name": "info", "endpoint": "/api/info"},
        {"name": "favicon", "endpoint": "/api/favicon"},
    ], "max_upload_mb": config.MAX_UPLOAD_BYTES // (1024 * 1024),
        "max_batch_files": config.MAX_BATCH_FILES}


@app.get("/", response_class=HTMLResponse, tags=["system"])
def home():
    from .ui import INDEX_HTML
    return INDEX_HTML


@app.post("/api/resize", tags=["images"])
async def resize(file: UploadFile = File(...),
                 width: int = Form(None), height: int = Form(None),
                 keep_aspect: bool = Form(True),
                 format: str = Form("png"), quality: int = Form(85)):
    image, _data = await read_image(file)
    result = image_ops.resize_image(image, width, height, keep_aspect)
    payload = image_ops.encode_image(result, format, quality)
    name = image_ops.output_filename(file.filename, "resized", format)
    return image_response(payload, name, format)


@app.post("/api/compress", tags=["images"])
async def compress(file: UploadFile = File(...),
                   quality: int = Form(80), format: str = Form("jpg"),
                   max_width: int = Form(None)):
    image, _data = await read_image(file)
    if max_width:
        image = image_ops.resize_image(image, width=max_width)
    payload = image_ops.compress_image(image, quality=quality, fmt=format)
    name = image_ops.output_filename(file.filename, "compressed", format)
    return image_response(payload, name, format)


@app.post("/api/convert", tags=["images"])
async def convert(file: UploadFile = File(...),
                  format: str = Form("png"), quality: int = Form(85)):
    image, _data = await read_image(file)
    payload = image_ops.convert_image(image, fmt=format, quality=quality)
    name = image_ops.output_filename(file.filename, "converted", format)
    return image_response(payload, name, format)


@app.post("/api/crop", tags=["images"])
async def crop(file: UploadFile = File(...),
               x: int = Form(...), y: int = Form(...),
               width: int = Form(...), height: int = Form(...),
               format: str = Form("png"), quality: int = Form(85)):
    image, _data = await read_image(file)
    result = image_ops.crop_image(image, x, y, width, height)
    payload = image_ops.encode_image(result, format, quality)
    name = image_ops.output_filename(file.filename, "cropped", format)
    return image_response(payload, name, format)


@app.post("/api/rotate", tags=["images"])
async def rotate(file: UploadFile = File(...),
                 angle: float = Form(90), flip: str = Form("none"),
                 format: str = Form("png"), quality: int = Form(85)):
    image, _data = await read_image(file)
    result = image_ops.rotate_flip_image(image, angle, flip)
    payload = image_ops.encode_image(result, format, quality)
    name = image_ops.output_filename(file.filename, "rotated", format)
    return image_response(payload, name, format)


@app.post("/api/watermark", tags=["images"])
async def watermark(file: UploadFile = File(...),
                    text: str = Form(...),
                    position: str = Form("bottom-right"),
                    opacity: int = Form(60),
                    font_size: int = Form(None),
                    format: str = Form("png"), quality: int = Form(85)):
    image, _data = await read_image(file)
    result = image_ops.watermark_image(image, text, position, opacity,
                                       font_size)
    payload = image_ops.encode_image(result, format, quality)
    name = image_ops.output_filename(file.filename, "watermarked", format)
    return image_response(payload, name, format)


@app.post("/api/filter", tags=["images"])
async def apply_filter(file: UploadFile = File(...),
                       name: str = Form(...), amount: float = Form(None),
                       format: str = Form("png"), quality: int = Form(85)):
    image, _data = await read_image(file)
    result = image_ops.apply_filter(image, name, amount)
    payload = image_ops.encode_image(result, format, quality)
    filename = image_ops.output_filename(file.filename, name.lower(), format)
    return image_response(payload, filename, format)


@app.post("/api/info", tags=["images"])
async def info(file: UploadFile = File(...)):
    image, data = await read_image(file)
    return image_ops.image_info(image, filename=file.filename,
                                file_size=len(data))


@app.post("/api/favicon", tags=["images"])
async def favicon(file: UploadFile = File(...),
                  include_ico: bool = Form(True)):
    image, _data = await read_image(file)
    payload = image_ops.favicon_zip(image, include_ico=include_ico)
    return Response(content=payload, media_type="application/zip",
                    headers={"Content-Disposition":
                             'attachment; filename="favicon-pack.zip"'})


@app.post("/api/batch", tags=["images"])
async def batch(files: list[UploadFile] = File(...),
                operation: str = Form("convert"),
                format: str = Form("png"), quality: int = Form(85),
                width: int = Form(None), height: int = Form(None),
                keep_aspect: bool = Form(True),
                angle: float = Form(90), flip: str = Form("none"),
                amount: float = Form(None)):
    if not files:
        raise ImageForgeError(400, "no_files", "Upload at least one image.")
    if len(files) > config.MAX_BATCH_FILES:
        raise ImageForgeError(
            400, "too_many_files",
            f"A batch can hold at most {config.MAX_BATCH_FILES} files.")
    payloads = []
    for upload in files:
        data = await upload.read(config.MAX_UPLOAD_BYTES + 1)
        if len(data) > config.MAX_UPLOAD_BYTES:
            raise ImageForgeError(413, "file_too_large",
                                  f"{upload.filename} is too large.")
        payloads.append((upload.filename or "image", data))
    params = {"format": format, "quality": quality, "width": width,
              "height": height, "keep_aspect": keep_aspect, "angle": angle,
              "flip": flip, "amount": amount}
    payload, _report = image_ops.batch_process(payloads, operation, params)
    return Response(content=payload, media_type="application/zip",
                    headers={"Content-Disposition":
                             'attachment; filename="imageforge-batch.zip"'})


# Static assets for the web page (CSS and JavaScript, no build step).
import os as _os
from fastapi.staticfiles import StaticFiles as _StaticFiles
_static_dir = _os.path.join(_os.path.dirname(__file__), "static")
if _os.path.isdir(_static_dir):
    app.mount("/static", _StaticFiles(directory=_static_dir), name="static")
