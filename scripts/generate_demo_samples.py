"""
Generates clean demonstration sample images under demo_samples/ so the FYP team can
immediately demonstrate both 'Likely Real' and 'Likely AI-Generated' detection workflows
during live presentations and viva evaluations.
"""

from pathlib import Path
import numpy as np
from PIL import Image, PngImagePlugin

OUT_DIR = Path(__file__).resolve().parent.parent / "demo_samples"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def create_camera_style_sample():
    """Creates a natural-noise textured photograph-like JPEG with authentic camera EXIF tags."""
    rng = np.random.default_rng(101)
    h, w = 480, 640
    yy, xx = np.mgrid[0:h, 0:w]
    # Natural sky-to-landscape gradient + organic multi-frequency texture + realistic sensor noise
    r = 90 + 60 * np.sin(xx / 95.0) + 45 * np.cos(yy / 80.0)
    g = 115 + 50 * np.cos(xx / 110.0) + 40 * np.sin(yy / 70.0)
    b = 140 - 40 * (yy / h) + 35 * np.sin((xx + yy) / 90.0)
    # Add fine sensor grain & micro-texture
    noise = rng.normal(0, 14.0, (h, w, 3))
    img_arr = np.stack([r, g, b], axis=-1) + noise
    img = Image.fromarray(np.clip(img_arr, 0, 255).astype(np.uint8), mode="RGB")

    exif = img.getexif()
    exif[0x010F] = "Canon"                  # Make
    exif[0x0110] = "Canon EOS R6"           # Model
    exif[0x0132] = "2026:11:15 14:22:10"    # DateTime
    img.save(OUT_DIR / "sample_authentic_camera.jpg", format="JPEG", quality=94, exif=exif)


def create_synthetic_style_sample():
    """Creates a smooth 512x512 diffusion-style PNG with synthetic metadata & spectral profile."""
    h, w = 512, 512
    yy, xx = np.mgrid[0:h, 0:w]
    r = 128 + 90 * np.sin(xx / 45.0) * np.cos(yy / 45.0)
    g = 110 + 85 * np.cos((xx - yy) / 60.0)
    b = 160 + 70 * np.sin((xx + yy) / 55.0)
    img_arr = np.stack([r, g, b], axis=-1)
    img = Image.fromarray(np.clip(img_arr, 0, 255).astype(np.uint8), mode="RGB")

    meta = PngImagePlugin.PngInfo()
    meta.add_text("Software", "Stable Diffusion XL / ComfyUI")
    meta.add_text("parameters", "photorealistic futuristic portrait, 8k, studio lighting")
    img.save(OUT_DIR / "sample_ai_generated.png", format="PNG", pnginfo=meta)


if __name__ == "__main__":
    create_camera_style_sample()
    create_synthetic_style_sample()
    print(f"Created demo samples in {OUT_DIR}")
