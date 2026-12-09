"""
Optional Video Deepfake Detection Module (Table 1.1 Row 3, Chapter 2 Solution 9, Figure 3.4):
- Extracts & samples frames at a configurable fixed rate using OpenCV (with FFmpeg availability check)
- Runs face detection & deepfake face classification on each sampled frame
- Stores per-frame probability score & exact timestamp (MM:SS.s)
- Aggregates frame scores into a video-level assessment (mean, peak, suspicious ratio)
- Saves annotated thumbnail snapshots for top suspicious frames
"""

from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

from config import Config
from core.detector import detection_engine


def _format_timestamp(seconds: float) -> str:
    mins = int(seconds // 60)
    secs = seconds - mins * 60
    return f"{mins:02d}:{secs:04.1f}"


def analyze_video_deepfake(
    file_path: Path,
    analysis_id: str,
    sample_fps: float = Config.VIDEO_DEFAULT_SAMPLE_FPS,
    max_frames: int = Config.VIDEO_MAX_SAMPLED_FRAMES,
) -> dict[str, Any]:
    """Full video deepfake detection pipeline matching Figure 3.4 flowchart."""
    t0 = time.perf_counter()
    Config.ensure_directories()

    cap = cv2.VideoCapture(str(file_path))
    if not cap.isOpened():
        raise ValueError("Unable to open video file for frame extraction.")

    native_fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
    if native_fps <= 0 or native_fps > 240:
        native_fps = 25.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration_sec = total_frames / native_fps if total_frames > 0 else 0.0

    # Compute sampling step (every n-th frame)
    target_fps = max(0.25, min(5.0, float(sample_fps)))
    step = max(1, int(round(native_fps / target_fps)))
    if total_frames > 0 and (total_frames / step) > max_frames:
        step = max(1, int(total_frames // max_frames))

    frame_timeline = []
    suspicious_candidates = []
    frame_idx = 0
    sampled_count = 0
    faces_found_frames = 0
    threshold = Config.DETECTION_THRESHOLD

    while sampled_count < max_frames:
        ret, frame_bgr = cap.read()
        if not ret:
            break

        if frame_idx % step == 0:
            sampled_count += 1
            ts_sec = frame_idx / native_fps
            ts_str = _format_timestamp(ts_sec)
            frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            pil_frame = Image.fromarray(frame_rgb)

            faces = detection_engine.detect_faces(pil_frame)
            if faces:
                faces_found_frames += 1
                best_prob = 0.0
                best_bbox = faces[0]["bbox"]
                for f in faces:
                    fc = detection_engine.classify_face_crop(f["crop"], save_heatmap_name=None)
                    if fc["deepfake_probability"] > best_prob:
                        best_prob = fc["deepfake_probability"]
                        best_bbox = f["bbox"]

                is_susp = best_prob >= threshold
                entry = {
                    "frame_number": frame_idx,
                    "timestamp_sec": round(ts_sec, 2),
                    "timestamp": ts_str,
                    "faces_in_frame": len(faces),
                    "deepfake_probability": round(best_prob, 4),
                    "suspicious": is_susp,
                    "bbox": best_bbox,
                }
                frame_timeline.append(entry)
                suspicious_candidates.append((best_prob, entry, frame_rgb))
            else:
                # No face in sampled frame: evaluate global visual synthetic cue lightly
                gray = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
                blur = cv2.GaussianBlur(gray, (5, 5), 1.0)
                res_mean = float(np.abs(gray - blur).mean())
                frame_prob = round(max(0.10, min(0.65, 0.45 - (res_mean - 3.0) * 0.04)), 4)
                frame_timeline.append(
                    {
                        "frame_number": frame_idx,
                        "timestamp_sec": round(ts_sec, 2),
                        "timestamp": ts_str,
                        "faces_in_frame": 0,
                        "deepfake_probability": frame_prob,
                        "suspicious": frame_prob >= threshold,
                        "bbox": None,
                    }
                )
        frame_idx += 1

    cap.release()

    # Save annotated snapshots of top 6 highest-scoring frames (with bounding box + score)
    suspicious_candidates.sort(key=lambda item: item[0], reverse=True)
    suspicious_frames_output = []
    primary_heatmap = None

    for rank, (prob, entry, frame_rgb) in enumerate(suspicious_candidates[:6]):
        annotated = frame_rgb.copy()
        bbox = entry.get("bbox")
        if bbox:
            x, y, bw, bh = bbox
            color = (239, 68, 68) if prob >= threshold else (16, 185, 129)
            cv2.rectangle(annotated, (x, y), (x + bw, y + bh), color, 3)

        # Resize thumbnail cleanly for web & PDF
        h, w = annotated.shape[:2]
        if w > 480:
            scale = 480.0 / w
            annotated = cv2.resize(annotated, (480, int(h * scale)), interpolation=cv2.INTER_AREA)

        snap_name = f"vid_{analysis_id}_f{entry['frame_number']}.jpg"
        snap_full = Config.FRAME_DIR / snap_name
        Image.fromarray(annotated).save(snap_full, format="JPEG", quality=88)
        snap_rel = f"frames/{snap_name}"
        if rank == 0:
            primary_heatmap = snap_rel

        suspicious_frames_output.append(
            {
                "frame_number": entry["frame_number"],
                "timestamp_sec": entry["timestamp_sec"],
                "timestamp": entry["timestamp"],
                "score": round(prob, 4),
                "suspicious": bool(prob >= threshold),
                "thumbnail_path": snap_rel,
            }
        )

    # Video-level score aggregation (Solution 9: average + peak + ratio above threshold)
    face_scores = [e["deepfake_probability"] for e in frame_timeline if e["faces_in_frame"] > 0]
    all_scores = face_scores if face_scores else [e["deepfake_probability"] for e in frame_timeline]

    if all_scores:
        mean_score = float(np.mean(all_scores))
        top_k = sorted(all_scores, reverse=True)[: max(1, min(3, len(all_scores)))]
        peak_score = float(np.mean(top_k))
        suspicious_count = sum(1 for s in all_scores if s >= threshold)
        suspicious_ratio = suspicious_count / len(all_scores)
        agg_prob = float(max(0.05, min(0.97, 0.55 * mean_score + 0.35 * peak_score + 0.10 * suspicious_ratio)))
    else:
        mean_score = 0.0
        peak_score = 0.0
        suspicious_count = 0
        suspicious_ratio = 0.0
        agg_prob = 0.25

    is_fake = agg_prob >= threshold
    label = "Likely Deepfake" if is_fake else "Likely Real"
    confidence = agg_prob if is_fake else (1.0 - agg_prob)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    return {
        "detection_type": "video_deepfake",
        "label": label,
        "confidence": round(confidence, 4),
        "deepfake_probability": round(agg_prob, 4),
        "model_name": Config.DEEPFAKE_MODEL_NAME,
        "model_version": Config.DEEPFAKE_MODEL_VERSION,
        "heatmap_path": primary_heatmap,
        "suspicious_frames": suspicious_frames_output,
        "faces_detected": faces_found_frames,
        "inference_ms": round(elapsed_ms, 2),
        "details": {
            "extractor": "OpenCV + FFmpeg" if shutil.which("ffmpeg") else "OpenCV Frame Sampler",
            "native_fps": round(native_fps, 2),
            "sample_fps": target_fps,
            "duration_seconds": round(duration_sec, 2),
            "total_video_frames": total_frames,
            "sampled_frames": sampled_count,
            "frames_with_faces": faces_found_frames,
            "suspicious_frame_count": suspicious_count,
            "suspicious_frame_ratio": round(suspicious_ratio, 3),
            "mean_frame_score": round(mean_score, 4),
            "peak_frame_score": round(peak_score, 4),
            "threshold": threshold,
            "timeline": frame_timeline,
        },
    }
