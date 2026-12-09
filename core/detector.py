"""
AI-Generated Image & Deepfake Face Detection Engine (Chapters 1-3):
- Modular, versioned PyTorch EfficientNet-B0 AI-Generated Image Classifier
- Face Detection (OpenCV Haar Cascade + overlap suppression) + Face Cropping & Normalization
- Hybrid Content+Trace Deepfake Face Classifier (EfficientNet-B0 + Constrained-Conv residuals)
- Genuine Grad-CAM Explainable-AI Heatmap Generation
- Red-Marked Visual Evidence Image highlighting exact changed/suspicious regions + human-readable location names
- Clear Real % vs Fake % breakdown and plain-English verdict explanations
"""

from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any, Optional

import cv2
import numpy as np
import torch
from PIL import Image

from config import Config
from ml.models import (
    INFERENCE_TRANSFORM,
    EfficientNetForensicClassifier,
    GradCAMGenerator,
    HybridContentTraceNet,
    load_model_checkpoint,
)


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, x))))


def _describe_grid_location(cx: float, cy: float, width: int, height: int) -> str:
    """Convert pixel center coordinates into plain English image location (e.g., Top-Left, Center)."""
    v_pos = "Top" if cy < height * 0.33 else ("Bottom" if cy > height * 0.67 else "Middle")
    h_pos = "Left" if cx < width * 0.33 else ("Right" if cx > width * 0.67 else "Center")
    if v_pos == "Middle" and h_pos == "Center":
        return "Center of Image"
    return f"{v_pos}-{h_pos} Area"


def _describe_face_subregion(face_cam: np.ndarray) -> list[str]:
    """Identify which parts of a cropped face (eyes, nose/cheeks, mouth/jaw, face edge) show strongest alteration."""
    h, w = face_cam.shape[:2]
    upper = float(face_cam[: int(h * 0.42), int(w * 0.18) : int(w * 0.82)].mean())
    middle = float(face_cam[int(h * 0.38) : int(h * 0.68), int(w * 0.2) : int(w * 0.8)].mean())
    lower = float(face_cam[int(h * 0.65) :, int(w * 0.18) : int(w * 0.82)].mean())
    border_mask = np.ones_like(face_cam, dtype=bool)
    border_mask[int(h * 0.18) : int(h * 0.82), int(w * 0.18) : int(w * 0.82)] = False
    edge = float(face_cam[border_mask].mean()) if border_mask.any() else 0.0

    zones = [
        ("Forehead & Eyes Region", upper),
        ("Cheeks & Nose Region", middle),
        ("Mouth & Jawline Region", lower),
        ("Face Outline / Blending Edge", edge),
    ]
    zones.sort(key=lambda z: z[1], reverse=True)
    top_val = zones[0][1]
    selected = [name for name, val in zones if val >= top_val * 0.82][:2]
    return selected or ["Whole Face Area"]


def create_red_marked_image(
    pil_img: Image.Image,
    cam_map: np.ndarray,
    is_fake: bool,
    faces: Optional[list[dict[str, Any]]] = None,
    verdict_tag: str = "Changed / Suspicious Area",
) -> tuple[Image.Image, list[dict[str, Any]]]:
    """
    Draw clear red highlight overlays, contour outlines, and labeled boxes onto the uploaded image
    showing exactly where the picture or face looks edited / AI-generated / deepfaked.
    Returns (annotated_pil_image, list_of_marked_regions).
    """
    rgb = np.array(pil_img.convert("RGB")).copy()
    h, w = rgb.shape[:2]
    cam = cv2.resize(cam_map.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    cam = np.clip(cam, 0.0, 1.0)

    marked_regions: list[dict[str, Any]] = []
    thickness = max(2, int(round(min(h, w) / 140)))
    font_scale = max(0.45, min(0.9, w / 850.0))

    # 1. Highlight flagged faces prominently in red if deepfake faces exist
    flagged_faces = [f for f in (faces or []) if f.get("deepfake_probability", 0) >= Config.DETECTION_THRESHOLD]
    for f in flagged_faces:
        x, y, bw, bh = f["bbox"]
        # Semi-transparent red tint inside face box
        roi = rgb[y : y + bh, x : x + bw]
        if roi.size > 0:
            red_tint = np.zeros_like(roi)
            red_tint[:, :, 0] = 239
            red_tint[:, :, 1] = 45
            red_tint[:, :, 2] = 45
            rgb[y : y + bh, x : x + bw] = np.uint8(0.76 * roi + 0.24 * red_tint)

        cv2.rectangle(rgb, (x, y), (x + bw, y + bh), (239, 45, 45), thickness + 1)
        pct = round(f["deepfake_probability"] * 100, 1)
        label_txt = f"Deepfake Face #{f['face_index']} ({pct}% Fake)"
        (tw, th), _ = cv2.getTextSize(label_txt, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 2)
        ly = max(th + 8, y - 6)
        cv2.rectangle(rgb, (x, ly - th - 8), (min(w - 2, x + tw + 10), ly + 2), (220, 38, 38), -1)
        cv2.putText(rgb, label_txt, (x + 5, ly - 3), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), 2, cv2.LINE_AA)

        parts = f.get("changed_parts") or ["Face Area"]
        marked_regions.append(
            {
                "region": f"Face #{f['face_index']} — {', '.join(parts)}",
                "type": "Deepfake Face Alteration",
                "score_percent": pct,
                "bbox": [x, y, bw, bh],
            }
        )

    # 2. Highlight strongest spatial anomaly contours from Grad-CAM + noise residual in red
    if is_fake:
        thresh_val = float(np.percentile(cam, 82))
        thresh_val = max(0.45, min(0.78, thresh_val))
        mask = (cam >= thresh_val).astype(np.uint8) * 255
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

        # Apply subtle translucent red glow over high-anomaly pixels
        red_mask_bool = mask > 0
        if red_mask_bool.any():
            overlay = rgb.copy()
            overlay[red_mask_bool, 0] = np.clip(overlay[red_mask_bool, 0] * 0.55 + 235 * 0.45, 0, 255)
            overlay[red_mask_bool, 1] = np.clip(overlay[red_mask_bool, 1] * 0.55 + 30 * 0.45, 0, 255)
            overlay[red_mask_bool, 2] = np.clip(overlay[red_mask_bool, 2] * 0.55 + 30 * 0.45, 0, 255)
            rgb = overlay.astype(np.uint8)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)

        min_area = (h * w) * 0.012
        drawn = 0
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < min_area or drawn >= 4:
                continue
            cv2.drawContours(rgb, [cnt], -1, (239, 45, 45), thickness)
            x, y, bw, bh = cv2.boundingRect(cnt)
            # Dashed/clean red corner box
            cv2.rectangle(rgb, (x, y), (x + bw, y + bh), (239, 68, 68), thickness)
            loc_name = _describe_grid_location(x + bw / 2.0, y + bh / 2.0, w, h)
            region_score = round(float(cam[y : y + bh, x : x + bw].mean()) * 100, 1)

            if not flagged_faces:
                tag = f"Marked #{drawn + 1}: {loc_name}"
                (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, font_scale * 0.85, 1)
                ly = max(th + 8, y - 4)
                cv2.rectangle(rgb, (x, ly - th - 6), (min(w - 2, x + tw + 8), ly + 2), (220, 38, 38), -1)
                cv2.putText(rgb, tag, (x + 4, ly - 2), cv2.FONT_HERSHEY_SIMPLEX, font_scale * 0.85, (255, 255, 255), 1, cv2.LINE_AA)

            marked_regions.append(
                {
                    "region": loc_name,
                    "type": verdict_tag,
                    "score_percent": region_score,
                    "bbox": [int(x), int(y), int(bw), int(bh)],
                }
            )
            drawn += 1

        # Fallback if anomaly is spread evenly across whole AI image (e.g., full diffusion render)
        if not marked_regions:
            pad = max(8, int(min(h, w) * 0.04))
            cv2.rectangle(rgb, (pad, pad), (w - pad, h - pad), (239, 45, 45), thickness + 1)
            marked_regions.append(
                {
                    "region": "Entire Image Surface",
                    "type": "Full-Image AI Generation Pattern",
                    "score_percent": round(float(cam.mean()) * 100, 1),
                    "bbox": [pad, pad, w - 2 * pad, h - 2 * pad],
                }
            )
    else:
        # Authentic / Likely Real image: add subtle green verification border
        cv2.rectangle(rgb, (4, 4), (w - 5, h - 5), (16, 185, 129), thickness)
        tag = "Looks Real - No Major Altered Areas Marked"
        (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, font_scale * 0.85, 2)
        cv2.rectangle(rgb, (10, 10), (min(w - 10, 20 + tw), 22 + th), (16, 185, 129), -1)
        cv2.putText(rgb, tag, (15, 16 + th), cv2.FONT_HERSHEY_SIMPLEX, font_scale * 0.85, (255, 255, 255), 2, cv2.LINE_AA)

    return Image.fromarray(rgb), marked_regions


class DetectionEngine:
    """Singleton modular detection service encapsulating PyTorch models & face detector."""

    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.ai_model_name = Config.AI_MODEL_NAME
        self.ai_model_version = Config.AI_MODEL_VERSION
        self.df_model_name = Config.DEEPFAKE_MODEL_NAME
        self.df_model_version = Config.DEEPFAKE_MODEL_VERSION
        self.threshold = Config.DETECTION_THRESHOLD

        self._ai_model: Optional[EfficientNetForensicClassifier] = None
        self._df_model: Optional[HybridContentTraceNet] = None
        self._ai_weights_loaded = False
        self._df_weights_loaded = False
        self._face_cascade = None

    def _ensure_models_loaded(self):
        if self._ai_model is None:
            self._ai_model = EfficientNetForensicClassifier(num_classes=2, pretrained=False).to(self.device)
            ai_ckpt = Config.MODEL_WEIGHTS_DIR / "efficientnet_ai_detector.pt"
            self._ai_weights_loaded = load_model_checkpoint(self._ai_model, ai_ckpt, self.device)
            self._ai_model.eval()

        if self._df_model is None:
            self._df_model = HybridContentTraceNet(num_classes=2, pretrained=False).to(self.device)
            df_ckpt = Config.MODEL_WEIGHTS_DIR / "efficientnet_deepfake_detector.pt"
            self._df_weights_loaded = load_model_checkpoint(self._df_model, df_ckpt, self.device)
            self._df_model.eval()

        if self._face_cascade is None:
            if hasattr(cv2, "CascadeClassifier") and hasattr(cv2, "data"):
                cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
                clf = cv2.CascadeClassifier(cascade_path)
                self._face_cascade = clf if not clf.empty() else False
            else:
                self._face_cascade = False

    def get_model_registry_info(self) -> list[dict[str, Any]]:
        """Expose active model metadata for Admin Panel & traceability."""
        ai_ckpt = Config.MODEL_WEIGHTS_DIR / "efficientnet_ai_detector.pt"
        df_ckpt = Config.MODEL_WEIGHTS_DIR / "efficientnet_deepfake_detector.pt"
        return [
            {
                "module": "AI-Generated Image Checker",
                "model_name": self.ai_model_name,
                "version": self.ai_model_version,
                "backbone": "EfficientNet-B0 (PyTorch) + Image Forensic Checks",
                "checkpoint_loaded": ai_ckpt.exists(),
                "device": str(self.device).upper(),
                "threshold": self.threshold,
            },
            {
                "module": "Face Deepfake Checker",
                "model_name": self.df_model_name,
                "version": self.df_model_version,
                "backbone": "Hybrid Content + Trace Net (EfficientNet-B0 + Constrained-Conv)",
                "checkpoint_loaded": df_ckpt.exists(),
                "device": str(self.device).upper(),
                "threshold": self.threshold,
            },
        ]

    # ------------------------------------------------------------------
    # FACE DETECTION & CROPPING
    # ------------------------------------------------------------------
    def detect_faces(self, pil_img: Image.Image) -> list[dict[str, Any]]:
        """Detect faces using OpenCV Haar Cascade with margin padding & overlap filtering."""
        self._ensure_models_loaded()
        rgb = np.array(pil_img.convert("RGB"))
        h, w = rgb.shape[:2]
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        gray = cv2.equalizeHist(gray)

        min_side = max(36, int(min(h, w) * 0.08))
        raw_boxes = []
        if self._face_cascade:
            raw_boxes = self._face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.12,
                minNeighbors=5,
                minSize=(min_side, min_side),
            )
        if len(raw_boxes) == 0:
            return []

        boxes = sorted(raw_boxes, key=lambda b: b[2] * b[3], reverse=True)
        selected = []
        for x, y, bw, bh in boxes:
            overlap = False
            for sx, sy, sbw, sbh in selected:
                ix1, iy1 = max(x, sx), max(y, sy)
                ix2, iy2 = min(x + bw, sx + sbw), min(y + bh, sy + sbh)
                inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
                union = bw * bh + sbw * sbh - inter
                if union > 0 and (inter / union) > 0.35:
                    overlap = True
                    break
            if not overlap:
                selected.append((int(x), int(y), int(bw), int(bh)))
            if len(selected) >= 6:
                break

        faces = []
        for idx, (x, y, bw, bh) in enumerate(selected):
            pad_x, pad_y = int(bw * 0.18), int(bh * 0.18)
            x1, y1 = max(0, x - pad_x), max(0, y - pad_y)
            x2, y2 = min(w, x + bw + pad_x), min(h, y + bh + pad_y)
            crop = pil_img.convert("RGB").crop((x1, y1, x2, y2))
            faces.append(
                {
                    "face_index": idx + 1,
                    "bbox": [x1, y1, x2 - x1, y2 - y1],
                    "crop": crop,
                }
            )
        return faces

    # ------------------------------------------------------------------
    # AI-GENERATED IMAGE CLASSIFICATION
    # ------------------------------------------------------------------
    def _compute_forensic_ai_signal(self, forensics: dict[str, Any]) -> tuple[float, dict[str, float]]:
        comp = forensics.get("compression_indicators", {}) or {}
        exif = forensics.get("exif_metadata", {}) or {}

        meta_ai = 0.92 if exif.get("ai_signature_found") else (0.58 if not exif.get("has_exif") else 0.22)
        if exif.get("camera_make") or exif.get("camera_model"):
            meta_ai = min(meta_ai, 0.18)

        hf_ratio = float(comp.get("fft_high_freq_ratio", 0.55))
        spectral_dev = abs(hf_ratio - 0.62)
        spectral_score = _sigmoid((spectral_dev - 0.12) * 9.0)

        res_mean = float(comp.get("noise_residual_mean", 3.5))
        res_std = float(comp.get("noise_residual_std", 4.0))
        smoothness_score = _sigmoid((2.4 - res_mean) * 0.85 + (0.95 - (res_std / max(res_mean, 0.2))) * 1.2)

        ela_inc = float(comp.get("ela_spatial_inconsistency", 1.2))
        sat_mean = float(comp.get("saturation_mean", 0.35))
        ela_color_score = _sigmoid((ela_inc - 2.2) * 0.65 + (sat_mean - 0.52) * 2.0)

        res_bonus = 0.14 if comp.get("is_square_ai_resolution") else 0.0

        combined = (
            0.28 * meta_ai
            + 0.28 * spectral_score
            + 0.24 * smoothness_score
            + 0.20 * ela_color_score
            + res_bonus
        )
        if exif.get("ai_signature_found"):
            combined = max(combined, 0.88)

        combined = float(max(0.05, min(0.96, combined)))
        sub_signals = {
            "camera_and_file_info": round(meta_ai, 3),
            "frequency_pattern_check": round(spectral_score, 3),
            "pixel_smoothness_check": round(smoothness_score, 3),
            "compression_and_color_check": round(ela_color_score, 3),
        }
        return combined, sub_signals

    def classify_ai_image(
        self,
        pil_img: Image.Image,
        forensics: dict[str, Any],
        residual_map: np.ndarray,
        analysis_id: str,
    ) -> tuple[dict[str, Any], np.ndarray]:
        """Run EfficientNet-B0 AI-Generated Image Detection + Grad-CAM; returns (result, cam_array)."""
        self._ensure_models_loaded()
        t0 = time.perf_counter()

        rgb = pil_img.convert("RGB")
        tensor = INFERENCE_TRANSFORM(rgb).unsqueeze(0).to(self.device)

        with torch.no_grad():
            logits = self._ai_model(tensor)
            probs = torch.softmax(logits, dim=1)[0]
            neural_fake_prob = float(probs[1].item())

        forensic_prob, sub_signals = self._compute_forensic_ai_signal(forensics)

        if self._ai_weights_loaded:
            ai_prob = 0.78 * neural_fake_prob + 0.22 * forensic_prob
            mode_note = "Fine-tuned EfficientNet-B0 + Forensic Checks"
        else:
            ai_prob = 0.82 * forensic_prob + 0.18 * neural_fake_prob
            mode_note = "EfficientNet-B0 + Forensic Pixel & Metadata Checks"

        ai_prob = float(max(0.04, min(0.97, ai_prob)))
        is_ai = ai_prob >= self.threshold
        label = "Likely AI-Generated" if is_ai else "Likely Real"
        confidence = ai_prob if is_ai else (1.0 - ai_prob)
        fake_pct = round(ai_prob * 100.0, 1)
        real_pct = round(100.0 - fake_pct, 1)

        gradcam = GradCAMGenerator(self._ai_model, self._ai_model.target_conv_layer)
        target_cls = 1 if is_ai else 0
        cam_map, heatmap_img = gradcam.generate(rgb, tensor, target_class=target_cls, forensic_prior=residual_map)

        Config.ensure_directories()
        hm_filename = f"gradcam_ai_{analysis_id}.png"
        hm_full = Config.HEATMAP_DIR / hm_filename
        heatmap_img.save(hm_full, format="PNG")
        hm_rel = f"heatmaps/{hm_filename}"

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        result = {
            "detection_type": "ai_generated",
            "label": label,
            "confidence": round(confidence, 4),
            "ai_probability": round(ai_prob, 4),
            "fake_percent": fake_pct,
            "real_percent": real_pct,
            "model_name": self.ai_model_name,
            "model_version": self.ai_model_version,
            "heatmap_path": hm_rel,
            "inference_ms": round(elapsed_ms, 2),
            "details": {
                "pipeline_mode": mode_note,
                "threshold": self.threshold,
                "real_percent": real_pct,
                "fake_percent": fake_pct,
                "verdict_type": "AI-Generated" if is_ai else "Real",
                "plain_summary": (
                    f"This picture looks like it was made by an AI tool ({fake_pct}% Fake / {real_pct}% Real)."
                    if is_ai
                    else f"This picture looks like a Real photograph ({real_pct}% Real / {fake_pct}% Fake)."
                ),
                "neural_score": round(neural_fake_prob, 4),
                "forensic_fusion_score": round(forensic_prob, 4),
                "sub_signals": sub_signals,
            },
        }
        return result, cam_map

    # ------------------------------------------------------------------
    # DEEPFAKE FACE DETECTION PIPELINE
    # ------------------------------------------------------------------
    def _analyze_face_forensics(self, face_crop: Image.Image) -> tuple[float, dict[str, float]]:
        rgb = np.asarray(face_crop.resize((224, 224)).convert("RGB"), dtype=np.float32)
        gray = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)

        inner = gray[45:179, 45:179]
        border_mask = np.ones_like(gray, dtype=bool)
        border_mask[38:186, 38:186] = False

        inner_sharp = float(cv2.Laplacian(inner, cv2.CV_32F).var())
        full_sharp = float(cv2.Laplacian(gray, cv2.CV_32F).var())
        sharp_mismatch = abs(inner_sharp - full_sharp) / max(full_sharp, 15.0)

        ycrcb = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2YCrCb).astype(np.float32)
        inner_cr = float(ycrcb[50:174, 50:174, 1].mean())
        border_cr = float(ycrcb[:, :, 1][border_mask].mean())
        inner_cb = float(ycrcb[50:174, 50:174, 2].mean())
        border_cb = float(ycrcb[:, :, 2][border_mask].mean())
        chroma_shift = math.hypot(inner_cr - border_cr, inner_cb - border_cb)

        blur = cv2.GaussianBlur(inner, (5, 5), 1.0)
        skin_residual = float(np.abs(inner - blur).mean())

        blend_cue = _sigmoid((sharp_mismatch - 0.32) * 4.5)
        chroma_cue = _sigmoid((chroma_shift - 9.5) * 0.25)
        texture_cue = _sigmoid((2.6 - skin_residual) * 0.9)

        score = float(max(0.05, min(0.96, 0.38 * blend_cue + 0.32 * chroma_cue + 0.30 * texture_cue)))
        return score, {
            "face_edge_blending": round(blend_cue, 3),
            "skin_color_mismatch": round(chroma_cue, 3),
            "skin_texture_smoothness": round(texture_cue, 3),
        }

    def classify_face_crop(
        self,
        face_crop: Image.Image,
        save_heatmap_name: Optional[str] = None,
    ) -> dict[str, Any]:
        self._ensure_models_loaded()
        rgb_crop = face_crop.convert("RGB")
        tensor = INFERENCE_TRANSFORM(rgb_crop).unsqueeze(0).to(self.device)

        with torch.no_grad():
            logits = self._df_model(tensor)
            probs = torch.softmax(logits, dim=1)[0]
            neural_df_prob = float(probs[1].item())

        face_forensic_prob, cues = self._analyze_face_forensics(rgb_crop)
        if self._df_weights_loaded:
            df_prob = 0.78 * neural_df_prob + 0.22 * face_forensic_prob
        else:
            df_prob = 0.80 * face_forensic_prob + 0.20 * neural_df_prob

        df_prob = float(max(0.04, min(0.97, df_prob)))
        is_fake = df_prob >= self.threshold
        label = "Likely Deepfake" if is_fake else "Likely Real"
        confidence = df_prob if is_fake else (1.0 - df_prob)

        hm_rel = None
        changed_parts = ["Whole Face Area"]
        if save_heatmap_name:
            gray = cv2.cvtColor(np.asarray(rgb_crop.resize((224, 224))), cv2.COLOR_RGB2GRAY).astype(np.float32)
            res_prior = np.abs(gray - cv2.GaussianBlur(gray, (5, 5), 1.0))
            gradcam = GradCAMGenerator(self._df_model, self._df_model.target_conv_layer)
            face_cam, hm_img = gradcam.generate(
                rgb_crop.resize((224, 224)),
                tensor,
                target_class=1 if is_fake else 0,
                forensic_prior=res_prior,
            )
            changed_parts = _describe_face_subregion(face_cam)
            Config.ensure_directories()
            hm_full = Config.HEATMAP_DIR / save_heatmap_name
            hm_img.save(hm_full, format="PNG")
            hm_rel = f"heatmaps/{save_heatmap_name}"

        fake_pct = round(df_prob * 100.0, 1)
        real_pct = round(100.0 - fake_pct, 1)
        return {
            "label": label,
            "confidence": round(confidence, 4),
            "deepfake_probability": round(df_prob, 4),
            "fake_percent": fake_pct,
            "real_percent": real_pct,
            "heatmap_path": hm_rel,
            "changed_parts": changed_parts,
            "cues": cues,
        }

    def analyze_image_deepfake(
        self,
        pil_img: Image.Image,
        analysis_id: str,
        ai_prob_hint: float = 0.5,
    ) -> Optional[dict[str, Any]]:
        """Detect faces, crop & normalize each face, run deepfake classifier & identify changed face regions."""
        t0 = time.perf_counter()
        faces = self.detect_faces(pil_img)
        if not faces:
            return None

        Config.ensure_directories()
        face_reports = []
        max_df_prob = 0.0
        primary_heatmap = None

        for f in faces:
            idx = f["face_index"]
            crop_name = f"face_{analysis_id}_{idx}.png"
            crop_full = Config.HEATMAP_DIR / crop_name
            f["crop"].resize((224, 224)).save(crop_full, format="PNG")

            hm_name = f"gradcam_face_{analysis_id}_{idx}.png"
            fc_res = self.classify_face_crop(f["crop"], save_heatmap_name=hm_name)
            blended_prob = float(max(0.04, min(0.97, 0.80 * fc_res["deepfake_probability"] + 0.20 * ai_prob_hint)))
            is_fake = blended_prob >= self.threshold
            conf = blended_prob if is_fake else (1.0 - blended_prob)
            fake_pct = round(blended_prob * 100.0, 1)
            real_pct = round(100.0 - fake_pct, 1)

            if blended_prob >= max_df_prob:
                max_df_prob = blended_prob
                primary_heatmap = fc_res["heatmap_path"]

            face_reports.append(
                {
                    "face_index": idx,
                    "bbox": f["bbox"],
                    "crop_path": f"heatmaps/{crop_name}",
                    "heatmap_path": fc_res["heatmap_path"],
                    "label": "Likely Deepfake" if is_fake else "Likely Real",
                    "confidence": round(conf, 4),
                    "deepfake_probability": round(blended_prob, 4),
                    "fake_percent": fake_pct,
                    "real_percent": real_pct,
                    "changed_parts": fc_res["changed_parts"],
                    "cues": fc_res["cues"],
                }
            )

        overall_is_fake = max_df_prob >= self.threshold
        overall_label = "Likely Deepfake" if overall_is_fake else "Likely Real"
        overall_conf = max_df_prob if overall_is_fake else (1.0 - max_df_prob)
        overall_fake_pct = round(max_df_prob * 100.0, 1)
        overall_real_pct = round(100.0 - overall_fake_pct, 1)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        return {
            "detection_type": "deepfake",
            "label": overall_label,
            "confidence": round(overall_conf, 4),
            "deepfake_probability": round(max_df_prob, 4),
            "fake_percent": overall_fake_pct,
            "real_percent": overall_real_pct,
            "model_name": self.df_model_name,
            "model_version": self.df_model_version,
            "heatmap_path": primary_heatmap,
            "faces_detected": len(face_reports),
            "inference_ms": round(elapsed_ms, 2),
            "details": {
                "faces_detected": len(face_reports),
                "threshold": self.threshold,
                "real_percent": overall_real_pct,
                "fake_percent": overall_fake_pct,
                "verdict_type": "Deepfake" if overall_is_fake else "Real",
                "plain_summary": (
                    f"Deepfake face detected ({overall_fake_pct}% Fake / {overall_real_pct}% Real). "
                    f"Changes appear strongest around: {', '.join(face_reports[0]['changed_parts'])}."
                    if overall_is_fake
                    else f"Detected face looks natural and authentic ({overall_real_pct}% Real / {overall_fake_pct}% Fake)."
                ),
                "faces": face_reports,
            },
        }

    def generate_red_mark_evidence(
        self,
        pil_img: Image.Image,
        cam_map: np.ndarray,
        ai_res: dict[str, Any],
        df_res: Optional[dict[str, Any]],
        analysis_id: str,
    ) -> tuple[str, list[dict[str, Any]]]:
        """Generate and save the Red-Marked image highlighting changed/suspicious areas."""
        is_df = bool(df_res and df_res["label"] == "Likely Deepfake")
        is_ai = ai_res["label"] == "Likely AI-Generated"
        any_fake = is_df or is_ai
        faces = df_res["details"]["faces"] if df_res else []

        verdict_tag = "Deepfake Face Change" if is_df else ("AI-Generated Pattern" if is_ai else "Verified Natural")
        red_img, regions = create_red_marked_image(
            pil_img=pil_img,
            cam_map=cam_map,
            is_fake=any_fake,
            faces=faces,
            verdict_tag=verdict_tag,
        )
        Config.ensure_directories()
        rm_filename = f"redmark_{analysis_id}.png"
        rm_full = Config.HEATMAP_DIR / rm_filename
        red_img.save(rm_full, format="PNG")
        return f"heatmaps/{rm_filename}", regions


detection_engine = DetectionEngine()
