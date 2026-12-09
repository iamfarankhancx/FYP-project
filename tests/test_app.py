"""
Comprehensive Functional, ML Pipeline, Red-Mark Evidence, Locked Video, PDF, and Security/RBAC Test Suite.
"""

from __future__ import annotations

import io
import re
from pathlib import Path

import numpy as np
import pytest
import torch
from PIL import Image, PngImagePlugin

from app import create_app
from ml.dataset_utils import source_level_split
from ml.evaluate import compute_full_metrics, fgsm_attack
from ml.models import EfficientNetForensicClassifier


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_fyp_detector.db"
    app = create_app(db_path=db_file)
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def _extract_csrf(html: str) -> str:
    m = re.search(r'name="csrf-token"\s+content="([^"]+)"', html)
    assert m, "CSRF meta tag missing from HTML"
    return m.group(1)


def _login(client, email: str, password: str):
    page = client.get("/login")
    token = _extract_csrf(page.get_data(as_text=True))
    return client.post(
        "/login",
        data={"email": email, "password": password, "csrf_token": token},
        follow_redirects=True,
    )


def _make_test_image_bytes(with_ai_tag: bool = False) -> bytes:
    arr = np.zeros((256, 256, 3), dtype=np.uint8)
    for y in range(256):
        arr[y, :, 0] = y
        arr[y, :, 1] = 255 - y
        arr[y, :, 2] = 128
    rng = np.random.default_rng(7)
    arr = np.clip(arr.astype(int) + rng.integers(-12, 13, arr.shape), 0, 255).astype(np.uint8)
    img = Image.fromarray(arr)
    buf = io.BytesIO()
    if with_ai_tag:
        meta = PngImagePlugin.PngInfo()
        meta.add_text("Software", "Stable Diffusion Automatic1111")
        img.save(buf, format="PNG", pnginfo=meta)
    else:
        img.save(buf, format="JPEG", quality=92)
    buf.seek(0)
    return buf.read()


def test_public_pages_branding_logo_eye_toggle_and_headers(client):
    r_home = client.get("/")
    assert r_home.status_code == 200
    html = r_home.get_data(as_text=True)
    assert "VeriLens" not in html
    assert "logo.svg" in html
    assert "favicon.png" in html
    assert "video-locked-modal" in html
    assert r_home.headers.get("X-Content-Type-Options") == "nosniff"
    assert r_home.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert "Content-Security-Policy" in r_home.headers

    # Password eye toggle on login & register
    r_login = client.get("/login")
    assert "togglePasswordVisibility('password'" in r_login.get_data(as_text=True)
    r_reg = client.get("/register")
    assert "togglePasswordVisibility('reg-password'" in r_reg.get_data(as_text=True)

    # Website Guide PDF downloadable
    r_guide = client.get("/guide/download")
    assert r_guide.status_code == 200
    assert r_guide.mimetype == "application/pdf"
    assert r_guide.data[:4] == b"%PDF"


def test_auth_registration_and_rbac(client):
    assert client.get("/dashboard").status_code == 302

    reg_page = client.get("/register")
    csrf = _extract_csrf(reg_page.get_data(as_text=True))
    res = client.post(
        "/register",
        data={
            "full_name": "Test Student",
            "email": "student@uni.edu",
            "password": "Password123!",
            "confirm_password": "Password123!",
            "csrf_token": csrf,
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Welcome, Test Student" in res.data

    # Regular user denied from /admin
    assert client.get("/admin").status_code == 403


def test_security_rejects_spoofed_file(client):
    _login(client, "user@fypdetector.edu", "User@1234")
    page = client.get("/analyze/image")
    csrf = _extract_csrf(page.get_data(as_text=True))

    resp = client.post(
        "/api/analyze/image",
        headers={"X-CSRF-Token": csrf},
        data={"file": (io.BytesIO(b"plain text disguised as jpg"), "fake.jpg")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 400
    assert "signature" in resp.get_json()["error"].lower()


def test_end_to_end_image_red_mark_real_fake_percent_and_pdf(client):
    _login(client, "user@fypdetector.edu", "User@1234")
    page = client.get("/analyze/image")
    csrf = _extract_csrf(page.get_data(as_text=True))

    img_bytes = _make_test_image_bytes(with_ai_tag=True)
    resp = client.post(
        "/api/analyze/image",
        headers={"X-CSRF-Token": csrf},
        data={"file": (io.BytesIO(img_bytes), "ai_sample.png")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["status"] == "completed"
    assert payload["ai_verdict"] == "Likely AI-Generated"
    analysis_id = payload["analysis_id"]

    # Results page displays Real % vs Fake %, verdict category, and Red-Marked image
    r_res = client.get(f"/results/{analysis_id}")
    assert r_res.status_code == 200
    html = r_res.get_data(as_text=True)
    assert "AI-Generated Image" in html
    assert "Real Score" in html
    assert "Fake Score" in html
    assert "Red Marks" in html
    assert "redmark_" in html

    # Download generated PDF Report
    r_pdf = client.get(f"/reports/{analysis_id}/download")
    assert r_pdf.status_code == 200
    assert r_pdf.mimetype == "application/pdf"
    assert r_pdf.data[:4] == b"%PDF"

    # History lists it & DELETE cleans it up
    assert b"ai_sample.png" in client.get("/history").data
    r_del = client.delete(f"/api/analyses/{analysis_id}", headers={"X-CSRF-Token": csrf})
    assert r_del.status_code == 200
    assert client.get(f"/results/{analysis_id}").status_code == 404


def test_video_section_is_locked_for_future_release(client):
    _login(client, "user@fypdetector.edu", "User@1234")
    r_page = client.get("/analyze/video")
    assert r_page.status_code == 200
    assert b"Locked For Now" in r_page.data

    csrf = _extract_csrf(r_page.get_data(as_text=True))
    r_api = client.post("/api/analyze/video", headers={"X-CSRF-Token": csrf})
    assert r_api.status_code == 423
    assert r_api.get_json().get("locked") is True


def test_admin_panel_and_logs(client):
    _login(client, "admin@fypdetector.edu", "Admin@1234")
    r_admin = client.get("/admin")
    assert r_admin.status_code == 200
    assert b"Admin Panel" in r_admin.data
    assert b"Security Logs" in r_admin.data


def test_ml_source_split_and_metrics():
    records = [{"path": f"vid{i % 10}_frame{i}.jpg", "label": i % 2, "source_id": f"vid{i % 10}"} for i in range(40)]
    tr, va, te = source_level_split(records, seed=42)
    assert {r["source_id"] for r in tr}.isdisjoint({r["source_id"] for r in va})
    assert {r["source_id"] for r in tr}.isdisjoint({r["source_id"] for r in te})
    assert {r["source_id"] for r in va}.isdisjoint({r["source_id"] for r in te})

    m = compute_full_metrics(np.array([0, 0, 1, 1]), np.array([0.1, 0.3, 0.8, 0.9]))
    assert m["accuracy"] == 1.0
    assert m["roc_auc"] == 1.0

    model = EfficientNetForensicClassifier(num_classes=2, pretrained=False)
    x = torch.randn(1, 3, 224, 224)
    x_adv = fgsm_attack(model, x, torch.tensor([1]), epsilon=0.02)
    assert x_adv.shape == x.shape
    assert not torch.allclose(x, x_adv)
