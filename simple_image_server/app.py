"""Starlette image server: upload page + serve images by filename."""
import contextlib
import os
import secrets
from pathlib import Path

import anyio
from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

import db
from decouple import config

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = config("UPLOAD_PATH")
MAX_UPLOAD_SIZE = config("MAX_UPLOAD_SIZE")
CHUNK_SIZE = 64 * 1024

ALLOWED_EXTENSIONS = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "gif": "image/gif",
    "webp": "image/webp",
}


async def upload_page(request: Request) -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "upload.html", media_type="text/html")


async def favicon(request: Request) -> FileResponse:
    return FileResponse(BASE_DIR / "favicon.ico", media_type="image/svg+xml")


async def upload(request: Request) -> JSONResponse:
    form = await request.form(max_files=1)
    file = form.get("file")
    if file is None or isinstance(file, str) or not file.filename:
        return JSONResponse({"error": "No file provided"}, status_code=400)

    extension = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if extension not in ALLOWED_EXTENSIONS:
        return JSONResponse(
            {"error": f"Unsupported extension '{extension}', allowed: {', '.join(ALLOWED_EXTENSIONS)}"},
            status_code=400,
        )

    filename = f"{secrets.token_urlsafe(16)}.{extension}"
    filepath = UPLOAD_DIR / filename

    size = 0
    try:
        async with await anyio.open_file(filepath, "wb") as out:
            while chunk := await file.read(CHUNK_SIZE):
                size += len(chunk)
                if size > MAX_UPLOAD_SIZE:
                    raise ValueError
                await out.write(chunk)
    except ValueError:
        filepath.unlink(missing_ok=True)
        return JSONResponse(
            {"error": f"File too large, max {MAX_UPLOAD_SIZE // (1024 * 1024)} MB"},
            status_code=413,
        )
    finally:
        await form.close()

    await db.add_image(filename, str(filepath))
    return JSONResponse(
        {"filename": filename, "url": str(request.url_for("get_image", filename=filename))},
        status_code=201,
    )


async def get_image(request: Request) -> FileResponse:
    filename = request.path_params["filename"]
    filepath = await db.get_filepath(filename)
    if filepath is None or not os.path.isfile(filepath):
        raise HTTPException(status_code=404, detail="Image not found")
    extension = filename.rsplit(".", 1)[-1].lower()
    return FileResponse(filepath, media_type=ALLOWED_EXTENSIONS.get(extension))


@contextlib.asynccontextmanager
async def lifespan(app: Starlette):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    await db.init_db()
    yield


routes = [
    Route("/", upload_page, methods=["GET"]),
    Route("/favicon.ico", favicon, methods=["GET"]),
    Route("/{filename:str}", get_image, methods=["GET"], name="get_image"),
]
for upload_url in config("UPLOAD_URIS", cast=lambda x: [s.strip() for s in x.split(",")]):
    routes.append(
        Route(f"/{upload_url}", upload, methods=["POST"])
    )

app = Starlette(routes=routes, lifespan=lifespan)
