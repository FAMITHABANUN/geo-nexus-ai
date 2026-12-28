"""Upload hardening shared by every document endpoint.

* ``UploadLimitMiddleware`` rejects unauthenticated (missing, malformed,
  expired, badly signed, revoked or inactive-user token) and oversized
  upload requests before the multipart body is parsed or spooled to disk.
  Token validation is the same ``authenticate_token`` function the API
  dependencies use. Users whose role may not upload (``UPLOAD_ROLES``,
  the same constant the endpoint dependency uses) get 403 before the body
  is read; the endpoint dependency still enforces roles as well.
* ``save_upload_file`` streams to a fresh, uuid-named file, enforces the
  size limit, and validates real PDF content; on any failure the partial
  file is removed.
* ``get_safe_filename`` produces a display-safe name; stored names are
  always server-generated uuids, never client-supplied.
"""

from __future__ import annotations

import logging
import re
import time
from pathlib import Path

from fastapi import HTTPException, UploadFile
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from backend.auth import database
from backend.auth.dependencies import authenticate_token
from backend.auth.permissions import UPLOAD_ROLES
from document_processing.pdf_reader import validate_pdf_file
from document_processing.ocr import IMAGE_FORMATS, validate_image_file


logger = logging.getLogger("geo_nexus.uploads")

MAX_UPLOAD_SIZE = 10 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024

# Multipart framing and small form fields add a little to the file size.
REQUEST_OVERHEAD_ALLOWANCE = 1024 * 1024

UPLOAD_PATHS = frozenset({
    "/upload-document",
    "/extract-text",
    "/analyze-document",
})

# A real JWT from this application is a few hundred bytes. Anything far
# larger is refused without being decoded.
MAX_BEARER_TOKEN_LENGTH = 4096

MAX_FILENAME_LENGTH = 200
ALLOWED_EXTENSIONS = frozenset({".pdf", *IMAGE_FORMATS})
UNSUPPORTED_TYPE_MESSAGE = (
    "Unsupported file type. Upload a PDF file, or a PNG, JPG or TIFF image."
)
_SIGNATURES = {
    "PNG": (b"\x89PNG\r\n\x1a\n",),
    "JPEG": (b"\xff\xd8\xff",),
    "TIFF": (b"II*\x00", b"MM\x00*"),
}
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")


def get_safe_filename(filename: str | None) -> str:
    """Return a display-safe base name (never a path)."""

    clean_filename = (filename or "document.pdf").replace("\\", "/")
    name = Path(clean_filename).name
    name = _CONTROL_CHARACTERS.sub("", name).strip().strip(".")

    if len(name) > MAX_FILENAME_LENGTH:
        extension = Path(name).suffix.lower()
        suffix = extension if extension in ALLOWED_EXTENSIONS else ""
        name = name[:MAX_FILENAME_LENGTH - len(suffix)] + suffix

    return name or "document.pdf"


def _unauthorized(detail: str = "Not authenticated") -> JSONResponse:
    return JSONResponse(
        {"detail": detail},
        status_code=401,
        headers={"WWW-Authenticate": "Bearer"}
    )


def _extract_bearer_token(raw_headers) -> str | None:
    """
    Return the bearer token, or None when the Authorization header is
    missing or malformed.

    Exactly one Authorization header is accepted. If several were sent,
    this guard and the endpoint dependency (which reads the first one)
    could judge different headers, so the request is refused outright.
    """

    values = [
        value for key, value in raw_headers
        if key.lower() == b"authorization"
    ]

    if len(values) != 1:
        return None

    try:
        text = values[0].decode("ascii")
    except UnicodeDecodeError:
        return None

    scheme, separator, token = text.partition(" ")

    if (
        scheme.lower() != "bearer"
        or not separator
        or not token
        or len(token) > MAX_BEARER_TOKEN_LENGTH
        or any(character.isspace() for character in token)
    ):
        return None

    return token


def _authenticate_sync(token: str) -> None:
    """
    Validate the token and the user's upload permission with a
    short-lived database session. Raises HTTPException (401 / 403).
    """

    db = database.SessionLocal()

    try:
        user = authenticate_token(token, db)

        if user.role not in UPLOAD_ROLES:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to access this resource."
            )
    finally:
        db.close()


class UploadLimitMiddleware:
    """Pure-ASGI guard for the upload endpoints."""

    def __init__(self, app, paths=UPLOAD_PATHS, max_body=None):
        self.app = app
        self.paths = paths
        self.max_body = max_body or (
            MAX_UPLOAD_SIZE + REQUEST_OVERHEAD_ALLOWANCE
        )

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"] not in self.paths
        ):
            await self.app(scope, receive, send)
            return

        headers = {
            key.lower(): value for key, value in scope["headers"]
        }

        # Callers without a valid token never get their body read, parsed
        # or written to disk. Fails closed on any validation problem.
        token = _extract_bearer_token(scope["headers"])

        if token is None:
            await _unauthorized()(scope, receive, send)
            return

        try:
            await run_in_threadpool(_authenticate_sync, token)

        except HTTPException as error:
            if error.status_code == 403:
                await JSONResponse(
                    {"detail": str(error.detail)},
                    status_code=403
                )(scope, receive, send)
            else:
                await _unauthorized(str(error.detail))(scope, receive, send)

            return

        except SQLAlchemyError:
            logger.exception("Upload authentication could not reach the database.")

            await JSONResponse(
                {"detail": "Authentication is temporarily unavailable."},
                status_code=503,
                headers={"Retry-After": "5"}
            )(scope, receive, send)
            return

        raw_length = headers.get(b"content-length")

        if raw_length is not None:
            try:
                declared_length = int(raw_length)
            except ValueError:
                declared_length = -1

            if declared_length < 0:
                await JSONResponse(
                    {"detail": "Invalid Content-Length header."},
                    status_code=400
                )(scope, receive, send)
                return

            if declared_length > self.max_body:
                await JSONResponse(
                    {"detail": "File too large. Maximum allowed size is 10 MB."},
                    status_code=413
                )(scope, receive, send)
                return

        received = 0
        limit = self.max_body

        async def limited_receive():
            nonlocal received

            message = await receive()

            if message["type"] == "http.request":
                received += len(message.get("body", b""))

                # Covers chunked bodies that have no Content-Length.
                if received > limit:
                    raise HTTPException(
                        status_code=413,
                        detail="File too large. Maximum allowed size is 10 MB."
                    )

            return message

        await self.app(scope, limited_receive, send)


async def save_upload_file(file: UploadFile, destination: Path) -> int:
    """
    Stream an upload to ``destination`` and validate it as a real PDF or image
    (chosen by the destination's extension).

    Returns the stored size in bytes. Any failure removes the partial
    file and raises an HTTPException with a safe message.
    """

    total_size = 0
    header = b""
    completed = False
    created = False

    try:
        # "xb" refuses to overwrite an existing file.
        with destination.open("xb") as buffer:
            created = True

            while True:
                chunk = await file.read(CHUNK_SIZE)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_UPLOAD_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File too large. Maximum allowed size is 10 MB."
                    )

                if len(header) < 1024:
                    header += chunk[:1024 - len(header)]

                buffer.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty."
            )

        suffix = destination.suffix.lower()
        image_format = IMAGE_FORMATS.get(suffix)

        if image_format:
            if not header.startswith(_SIGNATURES[image_format]):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid image file. Signature does not match."
                )
        elif b"%PDF-" not in header:
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file. PDF signature not found."
            )

        try:
            if image_format:
                validate_image_file(destination, suffix)
            else:
                validate_pdf_file(destination)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error))

        completed = True
        return total_size

    except HTTPException:
        raise

    except Exception:
        logger.exception("Unexpected failure while storing an upload.")

        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid or readable document."
        )

    finally:
        # Runs for every failure, including task cancellation and client
        # disconnects (BaseException), so no partial file is left behind.
        # (Never removes a file this call did not create.)
        if created and not completed:
            destination.unlink(missing_ok=True)


def remove_stale_temp_files(upload_dir: Path, max_age_seconds: int = 3600):
    """Delete leftover processing_*.pdf files from interrupted requests."""

    cutoff = time.time() - max_age_seconds

    for path in upload_dir.glob("processing_*"):
        try:
            if path.is_file() and path.stat().st_mtime < cutoff:
                path.unlink(missing_ok=True)
        except OSError:
            logger.warning("Could not remove a stale temporary upload.")
