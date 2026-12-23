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
    return "<h1>ImageForge</h1><p>See <a href='/docs'>/docs</a>.</p>"
