"""
Digital Forensics Analysis Module (Table 1.1 Row 4 & Chapter 2 Solutions 3, 5):
- File properties: type, MIME, size, resolution, aspect ratio, color mode, SHA-256 hash
- EXIF, PNG text chunks, and XMP/AI-generator metadata extraction
- Error Level Analysis (ELA) visual map & anomaly scoring
- Compression & post-processing indicators (JPEG blockiness, heavy compression warning)
- Frequency-domain FFT spectral & high-frequency noise residual metrics
- HSV color & extreme-channel statistics (inspired by Guo et al., 2018)
- Explicit warning that metadata alone is not proof
"""

from __future__ import annotations

import io
import math
import re
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np
from PIL import ExifTags, Image

from config import Config

METADATA_WARNING = (
    "Metadata Warning: EXIF, XMP, and file headers provide supporting forensic context only and "
    "cannot by themselves prove whether media is authentic or synthetic. Metadata is routinely "
    "stripped by social media platforms or can be deliberately forged."
)

AI_SOFTWARE_SIGNATURES = [
    "midjourney",
    "stable diffusion",
    "automatic1111",
    "comfyui",
    "dall-e",
    "dalle",
    "openai",
    "firefly",
    "adobe firefly",
    "leonardo",
    "ideogram",
    "flux",
    "imagen",
    "invokeai",
    "novelai",
    "dreamstudio",
    "c2pa",
    "trainedalgorithmicmedia",
    "bing image creator",
    "playground ai",
]

EDITING_SOFTWARE_SIGNATURES = [
    "photoshop",
    "gimp",
    "lightroom",
    "canva",
    "snapseed",
    "faceapp",
    "remini",
    "picsart",
    "affinity",
    "pixelmator",
    "capture one",
]


def _safe_str(val: Any) -> str:
    if isinstance(val, bytes):
        try:
            return val.decode("utf-8", errors="ignore").strip()[:300]
        except Exception:
            return repr(val)[:200]
    return str(val).strip()[:300]


def extract_exif_and_metadata(file_path: Path) -> dict[str, Any]:
    """Extract EXIF tags, PNG text chunks, ICC profile presence, and AI/editing tool signatures."""
    metadata: dict[str, Any] = {
        "has_exif": False,
        "camera_make": None,
        "camera_model": None,
        "software": None,
        "datetime_original": None,
        "has_gps": False,
        "has_icc_profile": False,
        "ai_signature_found": False,
        "ai_signature_matches": [],
        "editing_software_found": False,
        "raw_tags": {},
        "png_chunks": {},
    }

    with Image.open(file_path) as img:
        info = img.info or {}
        metadata["has_icc_profile"] = "icc_profile" in info

        # Extract EXIF
        try:
            exif_data = img.getexif()
            if exif_data and len(exif_data) > 0:
                metadata["has_exif"] = True
                for tag_id, value in exif_data.items():
                    tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                    sval = _safe_str(value)
                    if not sval:
                        continue
                    metadata["raw_tags"][tag_name] = sval
                    low_tag = tag_name.lower()
                    if low_tag == "make":
                        metadata["camera_make"] = sval
                    elif low_tag == "model":
                        metadata["camera_model"] = sval
                    elif low_tag == "software":
                        metadata["software"] = sval
                    elif low_tag in ("datetimeoriginal", "datetime"):
                        metadata["datetime_original"] = metadata["datetime_original"] or sval
                    elif "gps" in low_tag:
                        metadata["has_gps"] = True
        except Exception:
            pass

        # Extract PNG/WebP text chunks (Stable Diffusion / ComfyUI / Midjourney prompts often appear here)
        for k, v in info.items():
            if k in ("icc_profile", "exif", "dpi"):
                continue
            if isinstance(v, (str, bytes)):
                sval = _safe_str(v)
                if sval:
                    metadata["png_chunks"][str(k)] = sval

    # Scan raw file header & tail bytes for XMP / C2PA / AI generator strings
    try:
        raw_bytes = file_path.read_bytes()
        # Inspect first 64KB and last 32KB where XMP/C2PA/text chunks live
        scan_slice = raw_bytes[:65536] + b"\n" + raw_bytes[-32768:]
        scan_text = scan_slice.decode("latin-1", errors="ignore").lower()
    except Exception:
        scan_text = ""

    combined_text = (
        " ".join(metadata["raw_tags"].values())
        + " "
        + " ".join(metadata["png_chunks"].values())
        + " "
        + scan_text
    ).lower()

    ai_hits = [sig for sig in AI_SOFTWARE_SIGNATURES if sig in combined_text]
    edit_hits = [sig for sig in EDITING_SOFTWARE_SIGNATURES if sig in combined_text]

    metadata["ai_signature_found"] = len(ai_hits) > 0
    metadata["ai_signature_matches"] = sorted(set(ai_hits))
    metadata["editing_software_found"] = len(edit_hits) > 0
    metadata["editing_software_matches"] = sorted(set(edit_hits))
    return metadata


def compute_ela(pil_img: Image.Image, quality: int = 90) -> tuple[Image.Image, dict[str, float]]:
    """
    Error Level Analysis (ELA):
    Re-compresses RGB image at fixed JPEG quality and measures pixel-wise error residuals.
    """
    rgb = pil_img.convert("RGB")
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    recompressed = Image.open(buf).convert("RGB")

    orig_arr = np.asarray(rgb, dtype=np.float32)
    recomp_arr = np.asarray(recompressed, dtype=np.float32)
    diff = np.abs(orig_arr - recomp_arr)

    mean_err = float(diff.mean())
    std_err = float(diff.std())
    max_err = float(diff.max())

    # Block-level ELA variance to detect localized tampering / inconsistent regions
    gray_diff = diff.mean(axis=2)
    h, w = gray_diff.shape
    bh, bw = max(1, h // 8), max(1, w // 8)
    block_means = []
    for r in range(0, h - bh + 1, bh):
        for c in range(0, w - bw + 1, bw):
            block_means.append(float(gray_diff[r : r + bh, c : c + bw].mean()))
    spatial_inconsistency = float(np.std(block_means)) if block_means else 0.0

    # Enhance ELA visually for forensic inspection
    scale = 255.0 / max(max_err, 15.0)
    ela_vis = np.clip(diff * min(scale, 18.0), 0, 255).astype(np.uint8)
    return Image.fromarray(ela_vis), {
        "ela_mean": round(mean_err, 3),
        "ela_std": round(std_err, 3),
        "ela_max": round(max_err, 2),
        "ela_spatial_inconsistency": round(spatial_inconsistency, 3),
    }


def compute_compression_and_spectral_cues(pil_img: Image.Image) -> tuple[dict[str, Any], np.ndarray]:
    """
    Compute compression indicators (8x8 JPEG blockiness), 2D FFT spectral roll-off,
    high-frequency noise residual energy, and HSV / extreme-channel statistics.
    Returns (metrics_dict, spatial_residual_map).
    """
    rgb = np.asarray(pil_img.convert("RGB"), dtype=np.float32)
    h, w = rgb.shape[:2]

    # Resize large images for consistent spectral measurement
    if max(h, w) > 512:
        scale = 512.0 / max(h, w)
        rgb_proc = cv2.resize(rgb, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    else:
        rgb_proc = rgb

    gray = cv2.cvtColor(rgb_proc.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)

    # 1. JPEG 8x8 block boundary discontinuity ratio (compression indicator - Solution 3)
    if gray.shape[0] >= 32 and gray.shape[1] >= 32:
        h_diff = np.abs(np.diff(gray, axis=1))
        v_diff = np.abs(np.diff(gray, axis=0))
        b_cols = np.arange(7, h_diff.shape[1], 8)
        non_b_cols = np.setdiff1d(np.arange(h_diff.shape[1]), b_cols)
        b_rows = np.arange(7, v_diff.shape[0], 8)
        non_b_rows = np.setdiff1d(np.arange(v_diff.shape[0]), b_rows)

        b_energy = 0.5 * (
            float(h_diff[:, b_cols].mean()) + float(v_diff[b_rows, :].mean())
        )
        nb_energy = 0.5 * (
            float(h_diff[:, non_b_cols].mean()) + float(v_diff[non_b_rows, :].mean())
        )
        blockiness_ratio = float(b_energy / max(nb_energy, 1e-4))
    else:
        blockiness_ratio = 1.0

    # 2. High-frequency noise residual (SRM / Laplacian residual map)
    blurred = cv2.GaussianBlur(gray, (5, 5), 1.0)
    residual = np.abs(gray - blurred)
    residual_mean = float(residual.mean())
    residual_std = float(residual.std())
    # Laplacian sharpness / blur score
    lap_var = float(cv2.Laplacian(gray, cv2.CV_32F).var())

    # 3. 2D FFT Spectral High-Frequency Ratio
    f = np.fft.fft2(gray)
    fshift = np.fft.fftshift(f)
    mag = np.log1p(np.abs(fshift))
    cy, cx = mag.shape[0] // 2, mag.shape[1] // 2
    yy, xx = np.ogrid[: mag.shape[0], : mag.shape[1]]
    dist = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
    max_r = max(1.0, math.hypot(cy, cx))
    low_mask = dist <= (0.20 * max_r)
    mid_mask = (dist > 0.20 * max_r) & (dist <= 0.55 * max_r)
    high_mask = dist > 0.55 * max_r

    low_e = float(mag[low_mask].mean()) if low_mask.any() else 1.0
    mid_e = float(mag[mid_mask].mean()) if mid_mask.any() else 1.0
    high_e = float(mag[high_mask].mean()) if high_mask.any() else 1.0
    hf_ratio = float(high_e / max(low_e, 1e-4))
    mid_high_ratio = float(high_e / max(mid_e, 1e-4))

    # 4. HSV Saturation & Extreme Channels Prior (Guo et al., 2018)
    hsv = cv2.cvtColor(rgb_proc.astype(np.uint8), cv2.COLOR_RGB2HSV)
    sat_mean = float(hsv[:, :, 1].mean() / 255.0)
    sat_std = float(hsv[:, :, 1].std() / 255.0)
    dark_channel = float(rgb_proc.min(axis=2).mean() / 255.0)
    bright_channel = float(rgb_proc.max(axis=2).mean() / 255.0)

    # Heavy compression & quality heuristic
    heavy_compression = bool(blockiness_ratio > 1.18 or (lap_var < 25.0 and residual_mean < 1.8))
    if blockiness_ratio > 1.25:
        compression_level = "Heavy (Likely Social Media Re-encoded)"
    elif blockiness_ratio > 1.10:
        compression_level = "Moderate (Standard JPEG)"
    else:
        compression_level = "Low / Minimal Compression"

    metrics = {
        "jpeg_blockiness_ratio": round(blockiness_ratio, 3),
        "compression_level": compression_level,
        "heavy_compression_warning": heavy_compression,
        "noise_residual_mean": round(residual_mean, 3),
        "noise_residual_std": round(residual_std, 3),
        "laplacian_sharpness": round(lap_var, 2),
        "fft_high_freq_ratio": round(hf_ratio, 3),
        "fft_mid_high_ratio": round(mid_high_ratio, 3),
        "saturation_mean": round(sat_mean, 3),
        "saturation_std": round(sat_std, 3),
        "dark_channel_mean": round(dark_channel, 3),
        "bright_channel_mean": round(bright_channel, 3),
    }
    return metrics, residual


def run_image_forensics(
    file_path: Path,
    analysis_id: str,
    file_meta: dict[str, Any],
) -> tuple[dict[str, Any], np.ndarray]:
    """Execute complete digital forensics pipeline for an uploaded image."""
    with Image.open(file_path) as img:
        width, height = img.size
        img_format = (img.format or file_meta.get("extension") or "UNKNOWN").upper()
        color_mode = img.mode
        ela_img, ela_stats = compute_ela(img)
        comp_stats, residual_map = compute_compression_and_spectral_cues(img)

    exif_meta = extract_exif_and_metadata(file_path)

    # Save ELA forensic heatmap image
    Config.ensure_directories()
    ela_filename = f"ela_{analysis_id}.png"
    ela_full_path = Config.HEATMAP_DIR / ela_filename
    ela_img.save(ela_full_path, format="PNG")
    ela_rel_path = f"heatmaps/{ela_filename}"

    compression_indicators = {
        **ela_stats,
        **comp_stats,
        "color_mode": color_mode,
        "megapixels": round((width * height) / 1_000_000.0, 2),
        "aspect_ratio": f"{width}:{height}",
        "is_square_ai_resolution": bool(width == height and width in (512, 768, 1024, 1536, 2048)),
    }

    # Generate clear human-readable forensic notes
    notes = []
    if exif_meta["ai_signature_found"]:
        notes.append(
            f"Metadata contains potential AI-generation tool markers: {', '.join(exif_meta['ai_signature_matches'])}."
        )
    if exif_meta["editing_software_found"]:
        notes.append(
            f"Image editing software trace detected in metadata: {', '.join(exif_meta['editing_software_matches'])}."
        )
    if not exif_meta["has_exif"]:
        notes.append(
            "No camera EXIF metadata found. While common in AI-generated images, social media platforms also strip EXIF."
        )
    elif exif_meta["camera_make"] or exif_meta["camera_model"]:
        notes.append(
            f"Camera capture EXIF present ({exif_meta.get('camera_make') or ''} {exif_meta.get('camera_model') or ''})."
        )
    if compression_indicators["heavy_compression_warning"]:
        notes.append(
            "Heavy compression / re-encoding indicators detected — classifier confidence may be less reliable on degraded inputs."
        )
    if compression_indicators["is_square_ai_resolution"]:
        notes.append(
            f"Standard generative-model output resolution detected ({width}x{height})."
        )
    notes.append(METADATA_WARNING)

    result = {
        "file_type": img_format,
        "mime_type": file_meta.get("mime_type", "image/unknown"),
        "resolution": f"{width} x {height}",
        "width": width,
        "height": height,
        "sha256_hash": file_meta.get("sha256", ""),
        "exif_metadata": exif_meta,
        "compression_indicators": compression_indicators,
        "ela_path": ela_rel_path,
        "forensic_notes": " ".join(notes),
        "metadata_warning": METADATA_WARNING,
    }
    return result, residual_map


def run_video_forensics(file_path: Path, file_meta: dict[str, Any]) -> dict[str, Any]:
    """Extract forensic container & stream metadata for uploaded videos."""
    cap = cv2.VideoCapture(str(file_path))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fourcc_int = int(cap.get(cv2.CAP_PROP_FOURCC) or 0)
    codec = "".join([chr((fourcc_int >> 8 * i) & 0xFF) for i in range(4)]).strip()
    codec = re.sub(r"[^A-Za-z0-9_.-]", "", codec) or "Unknown"
    duration_sec = round(frame_count / fps, 2) if fps > 0 else 0.0
    cap.release()

    bitrate_kbps = round((file_meta.get("file_size", 0) * 8) / max(duration_sec, 0.1) / 1000.0, 1)
    heavy_compression = bool(bitrate_kbps > 0 and bitrate_kbps < 800 and (width * height) >= (640 * 480))

    comp_indicators = {
        "fps": round(fps, 2),
        "total_frames": frame_count,
        "duration_seconds": duration_sec,
        "codec": codec,
        "estimated_bitrate_kbps": bitrate_kbps,
        "heavy_compression_warning": heavy_compression,
        "compression_level": "Heavy (Low Bitrate)" if heavy_compression else "Standard Video Encoding",
    }

    notes = [
        f"Video container analyzed: {width}x{height} at {round(fps, 2)} FPS ({duration_sec}s, codec: {codec}).",
    ]
    if heavy_compression:
        notes.append(
            "Low video bitrate relative to resolution suggests strong H.264/social-platform compression, which can attenuate forensic traces."
        )
    notes.append(METADATA_WARNING)

    return {
        "file_type": file_meta.get("extension", "MP4"),
        "mime_type": file_meta.get("mime_type", "video/mp4"),
        "resolution": f"{width} x {height}",
        "width": width,
        "height": height,
        "sha256_hash": file_meta.get("sha256", ""),
        "exif_metadata": {
            "has_exif": False,
            "codec": codec,
            "fps": round(fps, 2),
            "duration_seconds": duration_sec,
            "total_frames": frame_count,
        },
        "compression_indicators": comp_indicators,
        "ela_path": None,
        "forensic_notes": " ".join(notes),
        "metadata_warning": METADATA_WARNING,
    }
