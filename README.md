# AI-Generated Image & Deepfake Detection System (Final Year Project)

A full-stack web application built for our university Final Year Project. Upload any photo to see clearly what percentage looks **Real** vs **Fake**, detect **AI-Generated Images** and **Face Deepfakes**, view **Red-Marked Changed Areas**, inspect **Camera Details (EXIF)** and **Safety Warnings**, and export a **PDF Report**.

---

## Key Features

- **Project Logo & Browser Tab Favicon**: Custom Shield-Eye logo shown in the browser tab (HTTP link), navbar, sign-in forms, and PDF reports.
- **Simple, Beginner-Friendly English**: Every page, button, and explanation is written in plain language anyone can understand.
- **Password Show/Hide Eye Toggle**: Click the eye icon on the Sign In and Create Account pages to check what you typed.
- **Clear Real % vs Fake % + Red-Marked Visual Proof**:
  - Clearly states whether a picture is a **Real Photo**, **AI-Generated Image**, or **Deepfake Face Detected**.
  - Draws **red boxes and highlights** directly onto the uploaded photo showing where edits or synthetic patterns appear, plus Grad-CAM Heat Map and Edit Map (ELA) views.
- **Locked Video Detection (Planned Future Work)**: Video checking displays a lock icon and an informative Coming-Soon popup modal explaining our planned future update.
- **Downloadable PDF Reports & Complete Website Guide PDF**:
  - Per-image check PDF report (`Download PDF Report`).
  - Complete page-by-page documentation of every screen in [`Project_Website_Guide.pdf`](Project_Website_Guide.pdf).
- **Admin Panel, Security & Supabase Support**: Role-based access, CSRF & magic-byte validation, rate limiting, security logs, local SQLite default, and ready-to-run [`supabase/schema.sql`](supabase/schema.sql).

---

## Quick Start (Windows)

1. Double-click [`run.bat`](run.bat) **OR** run:
   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```
2. Open **http://127.0.0.1:5000** in your browser.

### Demo Accounts (One-Click Buttons on `/login`)
- **Admin:** `admin@fypdetector.edu` / `Admin@1234`
- **Regular User:** `user@fypdetector.edu` / `User@1234`

### Run Automated Tests
```powershell
.\.venv\Scripts\pytest.exe -v
```
