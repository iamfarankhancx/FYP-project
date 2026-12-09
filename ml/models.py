"""
PyTorch Deep Learning Architectures & Explainable-AI Grad-CAM Module.
Implements:
  1. EfficientNetForensicClassifier (EfficientNet-B0 transfer learning backbone - Chapter 1 & 2)
  2. ConstrainedConv2d & HybridContentTraceNet (Content + Trace residual stream inspired by Kim & Cho, 2021)
  3. GradCAMGenerator (Explainable-AI spatial activation heatmaps on EfficientNet-B0 final conv block)
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image
from torchvision import models, transforms


# Standard ImageNet preprocessing for EfficientNet-B0 (224x224)
INFERENCE_TRANSFORM = transforms.Compose(
    [
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ]
)


class ConstrainedConv2d(nn.Module):
    """
    3-Channel Constrained Convolution Layer (Bayar & Stamm 2018; extended to RGB by Kim & Cho 2021).
    Suppresses semantic content (color, shading) and exposes low-level manipulation / generator traces
    by fixing the center kernel weight to -1 and normalizing surrounding weights to sum to +1.
    """

    def __init__(self, in_channels: int = 3, out_channels: int = 12, kernel_size: int = 5):
        super().__init__()
        self.kernel_size = kernel_size
        self.padding = kernel_size // 2
        self.weight = nn.Parameter(torch.randn(out_channels, in_channels, kernel_size, kernel_size) * 0.05)

    def _constrained_weight(self) -> torch.Tensor:
        w = self.weight.clone()
        mid = self.kernel_size // 2
        mask = torch.ones_like(w)
        mask[:, :, mid, mid] = 0.0
        w_masked = w * mask
        # Normalize non-center weights per filter & channel to sum to +1
        denom = w_masked.sum(dim=(2, 3), keepdim=True).clamp(min=1e-6)
        w_norm = w_masked / denom
        # Set center weight to -1/3 across RGB channels (per Kim & Cho 2021)
        w_norm[:, :, mid, mid] = -1.0 / max(1, w.shape[1])
        return w_norm

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return F.conv2d(x, self._constrained_weight(), padding=self.padding)


class EfficientNetForensicClassifier(nn.Module):
    """Fine-tunable EfficientNet-B0 classifier for AI-Generated / Deepfake media detection."""

    def __init__(self, num_classes: int = 2, pretrained: bool = False, dropout: float = 0.3):
        super().__init__()
        weights = models.EfficientNet_B0_Weights.DEFAULT if pretrained else None
        try:
            self.backbone = models.efficientnet_b0(weights=weights)
        except Exception:
            # Offline graceful fallback without crashing if pretrained cache unavailable
            self.backbone = models.efficientnet_b0(weights=None)

        in_features = self.backbone.classifier[1].in_features
        self.backbone.classifier = nn.Sequential(
            nn.Dropout(p=dropout, inplace=True),
            nn.Linear(in_features, num_classes),
        )

    @property
    def target_conv_layer(self) -> nn.Module:
        return self.backbone.features[-1][0]

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.backbone(x)

    def extract_features(self, x: torch.Tensor) -> torch.Tensor:
        feats = self.backbone.features(x)
        pooled = self.backbone.avgpool(feats)
        return torch.flatten(pooled, 1)


class HybridContentTraceNet(nn.Module):
    """
    Hybrid Content + Trace Feature Network (Chapter 2, Solution 1; Kim & Cho, 2021).
    Combines EfficientNet-B0 semantic features with a Constrained-Conv Trace Feature Extractor (TFE).
    """

    def __init__(self, num_classes: int = 2, pretrained: bool = False):
        super().__init__()
        self.content_net = EfficientNetForensicClassifier(num_classes=num_classes, pretrained=pretrained)
        self.trace_stream = nn.Sequential(
            ConstrainedConv2d(3, 16, kernel_size=5),
            nn.BatchNorm2d(16),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((1, 1)),
        )
        self.fusion_head = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(1280 + 64, 256),
            nn.ReLU(inplace=True),
            nn.Dropout(0.2),
            nn.Linear(256, num_classes),
        )

    @property
    def target_conv_layer(self) -> nn.Module:
        return self.content_net.target_conv_layer

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        c_feat = self.content_net.extract_features(x)
        t_feat = torch.flatten(self.trace_stream(x), 1)
        fused = torch.cat([c_feat, t_feat], dim=1)
        return self.fusion_head(fused)


class GradCAMGenerator:
    """
    Explainable-AI Grad-CAM (Gradient-weighted Class Activation Mapping).
    Hooks into EfficientNet-B0's final convolutional layer to highlight spatial regions
    that most strongly influenced the classifier's prediction.
    """

    def __init__(self, model: nn.Module, target_layer: nn.Module):
        self.model = model
        self.target_layer = target_layer
        self._activations: Optional[torch.Tensor] = None
        self._gradients: Optional[torch.Tensor] = None

    def generate(
        self,
        pil_image: Image.Image,
        input_tensor: torch.Tensor,
        target_class: int = 1,
        forensic_prior: Optional[np.ndarray] = None,
    ) -> Tuple[np.ndarray, Image.Image]:
        """
        Compute Grad-CAM heatmap and overlay it onto the original RGB image.
        Optionally blends high-frequency forensic anomaly spatial prior for crisp forensic focus.
        """
        self._activations = None
        self._gradients = None

        def fwd_hook(_module, _inp, output):
            self._activations = output.detach()

        def bwd_hook(_module, _grad_in, grad_out):
            self._gradients = grad_out[0].detach()

        h_fwd = self.target_layer.register_forward_hook(fwd_hook)
        h_bwd = self.target_layer.register_full_backward_hook(bwd_hook)

        try:
            self.model.eval()
            self.model.zero_grad(set_to_none=True)
            x = input_tensor.clone().detach().requires_grad_(True)
            logits = self.model(x)
            score = logits[0, target_class]
            score.backward()

            if self._activations is not None and self._gradients is not None:
                weights = self._gradients.mean(dim=(2, 3), keepdim=True)
                cam = (weights * self._activations).sum(dim=1, keepdim=True)
                cam = F.relu(cam)
                cam = cam.squeeze().cpu().numpy()
                if cam.max() > 1e-8:
                    cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
                else:
                    cam = np.zeros((7, 7), dtype=np.float32)
            else:
                cam = np.zeros((7, 7), dtype=np.float32)
        finally:
            h_fwd.remove()
            h_bwd.remove()

        rgb = np.array(pil_image.convert("RGB"))
        h, w = rgb.shape[:2]
        cam_resized = cv2.resize(cam.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        cam_resized = np.clip(cam_resized, 0.0, 1.0)

        # Fuse with high-frequency residual spatial map if provided (enhances localization)
        if forensic_prior is not None:
            prior_resized = cv2.resize(forensic_prior.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
            if prior_resized.max() > 1e-8:
                prior_resized = (prior_resized - prior_resized.min()) / (prior_resized.max() - prior_resized.min() + 1e-8)
            cam_resized = np.clip(0.65 * cam_resized + 0.35 * prior_resized, 0.0, 1.0)

        # Apply perceptual TURBO/JET heatmap overlay
        heatmap_uint8 = np.uint8(255 * cam_resized)
        heatmap_bgr = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
        heatmap_rgb = cv2.cvtColor(heatmap_bgr, cv2.COLOR_BGR2RGB)

        # Blend with adaptive alpha so high-activation regions stand out cleanly
        alpha = 0.45
        overlay = np.uint8(np.clip((1.0 - alpha) * rgb + alpha * heatmap_rgb, 0, 255))
        return cam_resized, Image.fromarray(overlay)


def load_model_checkpoint(model: nn.Module, checkpoint_path: Path, device: torch.device) -> bool:
    """Safely load fine-tuned weights if present; returns True if loaded."""
    if checkpoint_path.exists():
        try:
            state = torch.load(str(checkpoint_path), map_location=device, weights_only=True)
            if isinstance(state, dict) and "model_state_dict" in state:
                model.load_state_dict(state["model_state_dict"], strict=False)
            else:
                model.load_state_dict(state, strict=False)
            model.eval()
            return True
        except Exception:
            return False
    return False
