"""
Dataset Preprocessing, Source-Level Splitting & Degradation-Aware Augmentation
(Chapter 2, Solutions 3 & 6):
- Prevents data leakage by separating train / val / test strictly by source/video/identity ID
- Harmonizes real & synthetic images to identical format & resolution (removes format shortcuts)
- Implements degradation-aware augmentation (JPEG re-compression, resize, Gaussian noise, mild blur)
"""

from __future__ import annotations

import io
import random
from collections import defaultdict
from pathlib import Path
from typing import Callable, Optional

import numpy as np
from PIL import Image, ImageFilter
from torch.utils.data import Dataset
from torchvision import transforms


class RandomJPEGCompression:
    """Degradation-aware JPEG re-compression augmentation (Solution 3)."""

    def __init__(self, quality_range: tuple[int, int] = (40, 95), p: float = 0.5):
        self.quality_range = quality_range
        self.p = p

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() > self.p:
            return img
        q = random.randint(self.quality_range[0], self.quality_range[1])
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=q)
        buf.seek(0)
        return Image.open(buf).convert("RGB")


class RandomMildBlurOrNoise:
    """Simulates social-media re-encoding and sensor noise without destroying all high-freq cues."""

    def __init__(self, p: float = 0.35):
        self.p = p

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() > self.p:
            return img
        if random.random() < 0.5:
            return img.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.3, 1.0)))
        arr = np.asarray(img.convert("RGB"), dtype=np.float32)
        noise = np.random.normal(0.0, random.uniform(2.0, 7.0), arr.shape)
        return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8))


def build_train_transforms(image_size: int = 224) -> transforms.Compose:
    """Degradation-aware training transforms preserving forensic traces."""
    return transforms.Compose(
        [
            transforms.Resize((image_size, image_size)),
            transforms.RandomHorizontalFlip(p=0.5),
            RandomJPEGCompression(quality_range=(45, 95), p=0.5),
            RandomMildBlurOrNoise(p=0.3),
            transforms.ColorJitter(brightness=0.08, contrast=0.08, saturation=0.08),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )


def build_eval_transforms(image_size: int = 224, jpeg_quality: Optional[int] = None) -> transforms.Compose:
    """Evaluation transforms with optional fixed JPEG quality for multi-level robustness tests."""
    steps: list[Callable] = [transforms.Resize((image_size, image_size))]
    if jpeg_quality is not None:
        steps.append(RandomJPEGCompression(quality_range=(jpeg_quality, jpeg_quality), p=1.0))
    steps.extend(
        [
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )
    return transforms.Compose(steps)


def source_level_split(
    records: list[dict],
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    seed: int = 42,
) -> tuple[list[dict], list[dict], list[dict]]:
    """
    Split dataset strictly by source_id (e.g., video ID or identity ID) so frames from the same
    video or images of the same person NEVER leak across train, val, and test partitions.
    """
    rng = random.Random(seed)
    by_source: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        src = str(rec.get("source_id") or Path(rec["path"]).stem.split("_")[0])
        by_source[src].append(rec)

    sources = list(by_source.keys())
    rng.shuffle(sources)
    n = len(sources)
    n_train = int(n * train_ratio)
    n_val = int(n * val_ratio)

    train_srcs = set(sources[:n_train])
    val_srcs = set(sources[n_train : n_train + n_val])

    train_set, val_set, test_set = [], [], []
    for src, items in by_source.items():
        if src in train_srcs:
            train_set.extend(items)
        elif src in val_srcs:
            val_set.extend(items)
        else:
            test_set.extend(items)
    return train_set, val_set, test_set


class ForensicImageDataset(Dataset):
    """Generic PyTorch Dataset for Real (0) vs Synthetic/Deepfake (1) image folders."""

    def __init__(self, records: list[dict], transform: Optional[Callable] = None):
        self.records = records
        self.transform = transform or build_eval_transforms()

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, idx: int):
        rec = self.records[idx]
        img = Image.open(rec["path"]).convert("RGB")
        x = self.transform(img)
        y = int(rec["label"])
        return x, y
