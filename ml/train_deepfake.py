"""
Fine-Tuning Script for Facial Deepfake Detection (HybridContentTraceNet).
Combines EfficientNet-B0 content stream with Constrained-Convolution trace stream
(Chapter 2, Solution 1 & Kim & Cho, 2021) on cropped and normalized face images.

Usage:
  python ml/train_deepfake.py --data_dir path/to/cropped_faces --epochs 10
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
from ml.models import HybridContentTraceNet
from ml.train_efficientnet import scan_binary_folder


def train_deepfake(data_dir: Path, epochs: int = 10, batch_size: int = 32, lr: float = 1e-4, seed: int = 42):
    torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    records = scan_binary_folder(data_dir)
    if len(records) < 10:
        raise ValueError(f"Expected >= 10 cropped face images under {data_dir}/real and {data_dir}/fake.")

    train_recs, val_recs, _ = source_level_split(records, seed=seed)
    train_loader = DataLoader(
        ForensicImageDataset(train_recs, build_train_transforms()),
        batch_size=batch_size,
        shuffle=True,
    )
    val_loader = DataLoader(
        ForensicImageDataset(val_recs, build_eval_transforms()),
        batch_size=batch_size,
        shuffle=False,
    )

    model = HybridContentTraceNet(num_classes=2, pretrained=True).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)

    best_val_acc = 0.0
    Config.MODEL_WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    save_path = Config.MODEL_WEIGHTS_DIR / "efficientnet_deepfake_detector.pt"

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        for x, y in train_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad()
            loss = criterion(model(x), y)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * x.size(0)

        model.eval()
        correct, total = 0, 0
        with torch.no_grad():
            for x, y in val_loader:
                x, y = x.to(device), y.to(device)
                preds = model(x).argmax(dim=1)
                correct += int((preds == y).sum().item())
                total += y.size(0)
        val_acc = correct / max(total, 1)
        print(f"Epoch {epoch:02d}/{epochs} | Loss: {running_loss/max(len(train_recs),1):.4f} | Val Acc: {val_acc:.4f}")
        if val_acc >= best_val_acc:
            best_val_acc = val_acc
            torch.save({"model_state_dict": model.state_dict(), "val_acc": val_acc}, save_path)

    print(f"Saved best HybridContentTraceNet checkpoint to {save_path} (Val Acc: {best_val_acc:.4f})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fine-tune Hybrid Deepfake Face Classifier")
    parser.add_argument("--data_dir", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    train_deepfake(args.data_dir, args.epochs, args.batch_size, args.lr, args.seed)
