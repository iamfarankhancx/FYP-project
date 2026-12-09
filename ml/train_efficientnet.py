"""
Fine-Tuning Script for AI-Generated Image Detection (EfficientNet-B0 Transfer Learning).
Designed for both local workstations and Google Colab Free T4 GPUs (Chapter 1 & 2, Solution 8).

Expected dataset directory layout:
  data_dir/
    real/       (*.jpg, *.png, ...)
    synthetic/  (*.jpg, *.png, ...)

Usage:
  python ml/train_efficientnet.py --data_dir path/to/dataset --epochs 10 --batch_size 32
"""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from config import Config
from ml.dataset_utils import (
    ForensicImageDataset,
    build_eval_transforms,
    build_train_transforms,
    source_level_split,
)
from ml.models import EfficientNetForensicClassifier


def scan_binary_folder(data_dir: Path) -> list[dict]:
    records = []
    exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    for label_name, label_id in [("real", 0), ("synthetic", 1), ("fake", 1)]:
        folder = data_dir / label_name
        if not folder.exists():
            continue
        for p in folder.rglob("*"):
            if p.suffix.lower() in exts:
                records.append({"path": str(p), "label": label_id, "source_id": p.stem.split("_")[0]})
    return records


def train_model(data_dir: Path, epochs: int = 8, batch_size: int = 32, lr: float = 1e-4, seed: int = 42):
    torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    records = scan_binary_folder(data_dir)
    if len(records) < 10:
        raise ValueError(f"Expected >= 10 images under {data_dir}/real and {data_dir}/synthetic.")

    train_recs, val_recs, _ = source_level_split(records, seed=seed)
    train_loader = DataLoader(
        ForensicImageDataset(train_recs, build_train_transforms()),
        batch_size=batch_size,
        shuffle=True,
        num_workers=0,
    )
    val_loader = DataLoader(
        ForensicImageDataset(val_recs, build_eval_transforms()),
        batch_size=batch_size,
        shuffle=False,
        num_workers=0,
    )

    model = EfficientNetForensicClassifier(num_classes=2, pretrained=True).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

    best_val_acc = 0.0
    Config.MODEL_WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    save_path = Config.MODEL_WEIGHTS_DIR / "efficientnet_ai_detector.pt"

    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        for x, y in train_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad()
            loss = criterion(model(x), y)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * x.size(0)
        scheduler.step()

        model.eval()
        correct, total = 0, 0
        with torch.no_grad():
            for x, y in val_loader:
                x, y = x.to(device), y.to(device)
                preds = model(x).argmax(dim=1)
                correct += int((preds == y).sum().item())
                total += y.size(0)

        val_acc = correct / max(total, 1)
        print(f"Epoch {epoch:02d}/{epochs} | Train Loss: {total_loss/max(len(train_recs),1):.4f} | Val Acc: {val_acc:.4f}")
        if val_acc >= best_val_acc:
            best_val_acc = val_acc
            torch.save({"model_state_dict": model.state_dict(), "val_acc": val_acc}, save_path)

    print(f"Saved best EfficientNet-B0 AI checkpoint to {save_path} (Val Acc: {best_val_acc:.4f})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fine-tune EfficientNet-B0 AI Image Detector")
    parser.add_argument("--data_dir", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    train_model(args.data_dir, args.epochs, args.batch_size, args.lr, args.seed)
