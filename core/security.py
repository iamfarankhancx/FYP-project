"""
Application Security Module (Table 1.1 Row 8 & Chapter 2 Solution 4):
- Role-based access control (RBAC)
- Strict file validation (extension, magic bytes / MIME, size, decode integrity)
- CSRF token generation & verification
- Sliding-window rate limiter (mitigates adversarial detector probing)
- Defensive security headers (CSP, X-Frame-Options, X-Content-Type-Options)
"""

from __future__ import annotations

import hashlib
import secrets
import time
from collections import defaultdict, deque
from functools import wraps
from pathlib import Path
from typing import Callable, Optional, Tuple

from flask import abort, g, jsonify, redirect, request, session, url_for
from PIL import Image
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from config import Config

# Magic byte signatures for strict content validation
IMAGE_MAGIC_SIGNATURES = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"BM": "image/bmp",
    b"II*\x00": "image/tiff",
    b"MM\x00*": "image/tiff",
}

VIDEO_MAGIC_SIGNATURES = {
    b"\x1a\x45\xdf\xa3": "video/x-matroska",  # MKV / WebM
}


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter to defend against probing & brute force."""

    def __init__(self):
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, max_requests: int, window_seconds: int) -> Tuple[bool, int]:
        now = time.time()
        bucket = self._buckets[key]
        cutoff = now - window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            retry_after = max(1, int(window_seconds - (now - bucket[0])))
            return False, retry_after
        bucket.append(now)
        return True, 0


rate_limiter = SlidingWindowRateLimiter()


def get_client_ip() -> str:
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr or "127.0.0.1"


def get_csrf_token() -> str:
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def verify_csrf_token() -> bool:
    expected = session.get("_csrf_token")
    provided = (
        request.form.get("csrf_token")
        or request.headers.get("X-CSRF-Token")
        or (request.get_json(silent=True) or {}).get("csrf_token")
    )
    if not expected or not provided:
        return False
    return secrets.compare_digest(str(expected), str(provided))


def login_required(fn: Callable):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not getattr(g, "user", None):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required."}), 401
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn: Callable):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = getattr(g, "user", None)
        if not user:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required."}), 401
            return redirect(url_for("login", next=request.path))
        if user.get("role") != "admin":
            if request.path.startswith("/api/"):
                return jsonify({"error": "Administrator privileges required."}), 403
            abort(403)
        return fn(*args, **kwargs)

    return wrapper


def apply_security_headers(response):
    """Attach XSS, Clickjacking, and MIME-sniffing protection headers."""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdnjs.cloudflare.com; "
        "font-src 'self' https://fonts.gstatic.com https://cdnjs.cloudflare.com data:; "
        "img-src 'self' data: blob:; "
        "media-src 'self' blob:; "
        "connect-src 'self';"
    )
    return response


def detect_mime_from_bytes(header: bytes, ext: str) -> Optional[str]:
    """Identify true MIME type via magic-byte inspection."""
    # Check WebP (RIFF....WEBP)
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp"
    # Check AVI (RIFF....AVI )
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"AVI ":
        return "video/x-msvideo"
    # Check MP4 / MOV ISO Base Media (....ftyp)
    if len(header) >= 12 and header[4:8] == b"ftyp":
        brand = header[8:12]
        if brand == b"qt  ":
            return "video/quicktime"
        return "video/mp4"

    for sig, mime in IMAGE_MAGIC_SIGNATURES.items():
        if header.startswith(sig):
            return mime

    for sig, mime in VIDEO_MAGIC_SIGNATURES.items():
        if header.startswith(sig):
            if ext == ".webm":
                return "video/webm"
            return mime

    return None


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_and_store_upload(
    file_obj: Optional[FileStorage],
    media_type: str,
) -> Tuple[bool, str, Optional[dict]]:
    """
    Validate extension, file size, magic bytes / MIME, and actual decodable content.
    Saves file with an unpredictable UUID filename inside controlled storage.
    """
    if not file_obj or not file_obj.filename:
        return False, "No file selected for upload.", None

    original_name = secure_filename(file_obj.filename)
    if not original_name:
        return False, "Invalid filename.", None

    ext = Path(original_name).suffix.lower()
    if media_type == "image":
        allowed_exts = Config.ALLOWED_IMAGE_EXTENSIONS
        allowed_mimes = Config.ALLOWED_IMAGE_MIMES
        max_bytes = Config.MAX_IMAGE_SIZE_MB * 1024 * 1024
    elif media_type == "video":
        allowed_exts = Config.ALLOWED_VIDEO_EXTENSIONS
        allowed_mimes = Config.ALLOWED_VIDEO_MIMES
        max_bytes = Config.MAX_VIDEO_SIZE_MB * 1024 * 1024
    else:
        return False, "Unsupported media category.", None

    if ext not in allowed_exts:
        return (
            False,
            f"Rejected file extension '{ext}'. Allowed: {', '.join(sorted(allowed_exts))}.",
            None,
        )

    # Read file safely & check size
    file_obj.stream.seek(0)
    raw_bytes = file_obj.read(max_bytes + 1)
    file_size = len(raw_bytes)
    if file_size == 0:
        return False, "Uploaded file is empty.", None
    if file_size > max_bytes:
        limit_mb = max_bytes // (1024 * 1024)
        return False, f"File exceeds maximum allowed size of {limit_mb} MB.", None

    detected_mime = detect_mime_from_bytes(raw_bytes[:32], ext)
    if not detected_mime or detected_mime not in allowed_mimes:
        return (
            False,
            f"File content signature does not match a valid {media_type} format (detected: {detected_mime or 'unknown'}).",
            None,
        )

    # Persist to controlled storage with safe random filename
    Config.ensure_directories()
    safe_stored_name = f"{secrets.token_hex(16)}{ext}"
    dest_path = Config.UPLOAD_DIR / safe_stored_name
    dest_path.write_bytes(raw_bytes)

    # Content decode integrity verification
    if media_type == "image":
        try:
            with Image.open(dest_path) as img:
                img.verify()
            with Image.open(dest_path) as img:
                width, height = img.size
                if width < 32 or height < 32:
                    dest_path.unlink(missing_ok=True)
                    return False, "Image resolution is too small (minimum 32x32 pixels).", None
        except Exception:
            dest_path.unlink(missing_ok=True)
            return False, "File failed image content decoding integrity check.", None
    elif media_type == "video":
        try:
            import cv2

            cap = cv2.VideoCapture(str(dest_path))
            ok = cap.isOpened()
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) if ok else 0
            ret, _ = cap.read() if ok else (False, None)
            cap.release()
            if not ok or not ret or frame_count <= 0:
                dest_path.unlink(missing_ok=True)
                return False, "Video file could not be decoded or contains no readable frames.", None
        except Exception:
            dest_path.unlink(missing_ok=True)
            return False, "File failed video decoding integrity check.", None

    return (
        True,
        "File validated successfully.",
        {
            "original_name": original_name,
            "stored_name": safe_stored_name,
            "storage_path": str(dest_path),
            "relative_path": f"uploads/{safe_stored_name}",
            "file_size": file_size,
            "mime_type": detected_mime,
            "extension": ext.lstrip(".").upper(),
            "sha256": compute_sha256(dest_path),
        },
    )
