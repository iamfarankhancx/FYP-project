"""
VeriLens AI — Main Flask Application & REST API Server.
Implements all functional & security requirements from Chapters 1-3:
- Pages: Home, About & Evaluation, Login, Register, Dashboard, Image Analysis,
  Video Analysis, Results Workbench, History, Admin Command Center
- REST APIs: /api/analyze/image, /api/analyze/video, /api/analyses, /api/admin/*
- Security: RBAC, CSRF validation, sliding-window rate limiting, magic-byte file
  validation, parameterized queries, security headers, and comprehensive audit logging.
"""

from __future__ import annotations

import io
import json
import re
import time
from pathlib import Path
from typing import Optional

from flask import (
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from PIL import Image

from config import Config
from core.database import DatabaseRepository
from core.detector import detection_engine
from core.forensics import run_image_forensics, run_video_forensics
from core.pdf_report import generate_pdf_report
from core.risk_engine import assess_cybersecurity_risk
from core.security import (
    admin_required,
    apply_security_headers,
    get_client_ip,
    get_csrf_token,
    login_required,
    rate_limiter,
    validate_and_store_upload,
    verify_csrf_token,
)
from core.video_detector import analyze_video_deepfake


def create_app(db_path: Optional[Path] = None) -> Flask:
    Config.ensure_directories()
    app = Flask(__name__)
    app.config.from_object(Config)

    db = DatabaseRepository(db_path=db_path)
    app.db = db

    # ------------------------------------------------------------------
    # CONTEXT PROCESSORS, SESSION LOADER & SECURITY HEADERS
    # ------------------------------------------------------------------
    @app.before_request
    def load_logged_in_user():
        uid = session.get("user_id")
        g.user = db.get_user_by_id(uid) if uid else None
        if uid and (not g.user or not g.user.get("is_active")):
            session.clear()
            g.user = None

    @app.after_request
    def set_headers(response):
        return apply_security_headers(response)

    @app.context_processor
    def inject_globals():
        return {
            "app_name": Config.APP_NAME,
            "app_short_name": Config.APP_SHORT_NAME,
            "app_subtitle": Config.APP_SUBTITLE,
            "video_locked": Config.VIDEO_FEATURE_LOCKED,
            "current_user": getattr(g, "user", None),
            "csrf_token": get_csrf_token,
            "storage_mode": "Supabase Cloud" if Config.USE_SUPABASE else "Local Database & Storage",
        }

    def _load_evaluation_summary() -> dict:
        eval_file = Config.BASE_DIR / "ml" / "evaluation_results.json"
        if eval_file.exists():
            try:
                return json.loads(eval_file.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}

    def _enforce_rate_limit(scope: str, limit_tuple: tuple[int, int]):
        max_req, window = limit_tuple
        ident = f"{scope}:{g.user['user_id'] if g.user else get_client_ip()}"
        allowed, retry = rate_limiter.check(ident, max_req, window)
        if not allowed:
            db.log_security_event(
                "rate_limit",
                f"Rate limit exceeded on {scope} (retry in {retry}s)",
                user_id=g.user["user_id"] if g.user else None,
                ip_address=get_client_ip(),
            )
            return False, retry
        return True, 0

    def _can_access_analysis(analysis: dict) -> bool:
        if not g.user:
            return False
        return g.user["role"] == "admin" or analysis["user_id"] == g.user["user_id"]

    # ------------------------------------------------------------------
    # PUBLIC PAGES: HOME & ABOUT / METHODOLOGY
    # ------------------------------------------------------------------
    @app.route("/")
    def index():
        stats = db.get_dashboard_stats()
        eval_data = _load_evaluation_summary()
        return render_template("index.html", stats=stats, eval_data=eval_data)

    @app.route("/about")
    def about():
        eval_data = _load_evaluation_summary()
        models_info = detection_engine.get_model_registry_info()
        return render_template("about.html", eval_data=eval_data, models_info=models_info)

    @app.route("/guide/download")
    def download_website_guide():
        guide_path = Config.BASE_DIR / "Project_Website_Guide.pdf"
        if not guide_path.exists():
            abort(404)
        return send_file(
            io.BytesIO(guide_path.read_bytes()),
            mimetype="application/pdf",
            as_attachment=True,
            download_name="AI_Image_Deepfake_Detector_Website_Guide.pdf",
        )

    # ------------------------------------------------------------------
    # AUTHENTICATION ROUTES
    # ------------------------------------------------------------------
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            if not verify_csrf_token():
                flash("Invalid security token. Please refresh and try again.", "danger")
                return redirect(url_for("register"))

            ok, retry = _enforce_rate_limit("register", Config.RATE_LIMIT_LOGIN)
            if not ok:
                flash(f"Too many attempts. Please wait {retry} seconds.", "warning")
                return render_template("register.html"), 429

            full_name = (request.form.get("full_name") or "").strip()
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            confirm = request.form.get("confirm_password") or ""

            if len(full_name) < 2:
                flash("Please enter your full name (at least 2 characters).", "danger")
                return render_template("register.html")
            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
                flash("Please enter a valid email address.", "danger")
                return render_template("register.html")
            if len(password) < 8:
                flash("Password must be at least 8 characters long.", "danger")
                return render_template("register.html")
            if password != confirm:
                flash("Passwords do not match.", "danger")
                return render_template("register.html")
            if db.get_user_by_email(email):
                flash("An account with this email already exists.", "danger")
                return render_template("register.html")

            user = db.create_user(email=email, full_name=full_name, password=password, role="user")
            session["user_id"] = user["user_id"]
            db.log_security_event(
                "register",
                f"New user registered: {email}",
                user_id=user["user_id"],
                ip_address=get_client_ip(),
            )
            flash("Account created successfully! Welcome.", "success")
            return redirect(url_for("dashboard"))

        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user:
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            if not verify_csrf_token():
                flash("Invalid security token. Please refresh and try again.", "danger")
                return redirect(url_for("login"))

            ok, retry = _enforce_rate_limit("login", Config.RATE_LIMIT_LOGIN)
            if not ok:
                flash(f"Too many login attempts. Please wait {retry} seconds.", "warning")
                return render_template("login.html"), 429

            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            user = db.authenticate_user(email, password)

            if not user:
                db.log_security_event(
                    "login",
                    f"Failed login attempt for email: {email or 'empty'}",
                    ip_address=get_client_ip(),
                )
                flash("Invalid email or password, or account disabled.", "danger")
                return render_template("login.html"), 401

            session["user_id"] = user["user_id"]
            db.log_security_event(
                "login",
                f"Successful login ({user['role']}): {user['email']}",
                user_id=user["user_id"],
                ip_address=get_client_ip(),
            )
            flash(f"Welcome back, {user['full_name']}!", "success")
            next_url = request.args.get("next")
            if next_url and next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("dashboard"))

        return render_template("login.html")

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        if verify_csrf_token():
            db.log_security_event(
                "logout",
                f"User logged out: {g.user['email']}",
                user_id=g.user["user_id"],
                ip_address=get_client_ip(),
            )
            session.clear()
            flash("You have been securely signed out.", "info")
        return redirect(url_for("index"))

    # ------------------------------------------------------------------
    # USER DASHBOARD & ANALYSIS PAGES
    # ------------------------------------------------------------------
    @app.route("/dashboard")
    @login_required
    def dashboard():
        stats = db.get_dashboard_stats(user_id=g.user["user_id"])
        recent = db.list_analyses(user_id=g.user["user_id"], limit=6)
        return render_template("dashboard.html", stats=stats, recent_analyses=recent)

    @app.route("/analyze/image")
    @login_required
    def analyze_image_page():
        return render_template(
            "analyze_image.html",
            max_size_mb=Config.MAX_IMAGE_SIZE_MB,
            allowed_exts=sorted(Config.ALLOWED_IMAGE_EXTENSIONS),
        )

    @app.route("/analyze/video")
    @login_required
    def analyze_video_page():
        return render_template(
            "analyze_video.html",
            max_size_mb=Config.MAX_VIDEO_SIZE_MB,
            allowed_exts=sorted(Config.ALLOWED_VIDEO_EXTENSIONS),
            default_fps=Config.VIDEO_DEFAULT_SAMPLE_FPS,
            max_frames=Config.VIDEO_MAX_SAMPLED_FRAMES,
        )

    @app.route("/results/<analysis_id>")
    @login_required
    def results_page(analysis_id: str):
        analysis = db.get_full_analysis(analysis_id)
        if not analysis:
            abort(404)
        if not _can_access_analysis(analysis):
            abort(403)

        # Extract primary risk profile from results
        risk_profile = {}
        for r in analysis["results"]:
            if r.get("risk_categories"):
                risk_profile = r["risk_categories"]
                break

        return render_template("results.html", analysis=analysis, risk_profile=risk_profile)

    @app.route("/history")
    @login_required
    def history_page():
        media_filter = request.args.get("media_type", "")
        search_q = request.args.get("q", "")
        items = db.list_analyses(
            user_id=g.user["user_id"],
            media_type=media_filter if media_filter in ("image", "video") else None,
            search=search_q or None,
            limit=100,
        )
        return render_template(
            "history.html",
            analyses=items,
            media_filter=media_filter,
            search_q=search_q,
        )

    # ------------------------------------------------------------------
    # CORE DETECTION REST APIs (Image & Video)
    # ------------------------------------------------------------------
    @app.route("/api/analyze/image", methods=["POST"])
    @login_required
    def api_analyze_image():
        if not verify_csrf_token():
            return jsonify({"error": "Invalid CSRF token."}), 403

        ok, retry = _enforce_rate_limit("upload_image", Config.RATE_LIMIT_UPLOAD)
        if not ok:
            return jsonify({"error": f"Rate limit exceeded. Try again in {retry}s."}), 429

        file_obj = request.files.get("file")
        valid, msg, file_meta = validate_and_store_upload(file_obj, media_type="image")
        if not valid or not file_meta:
            db.log_security_event(
                "upload_rejected",
                f"Rejected image upload ({getattr(file_obj, 'filename', 'none')}): {msg}",
                user_id=g.user["user_id"],
                ip_address=get_client_ip(),
            )
            return jsonify({"error": msg}), 400

        t_start = time.perf_counter()
        cloud_path = db.supabase.upload_file(
            Path(file_meta["storage_path"]),
            file_meta["relative_path"],
            file_meta["mime_type"],
        )
        analysis_id = db.create_analysis(
            user_id=g.user["user_id"],
            file_name=file_meta["original_name"],
            media_type="image",
            file_size=file_meta["file_size"],
            storage_path=file_meta["relative_path"],
            cloud_path=cloud_path,
        )
        db.log_security_event(
            "upload",
            f"Validated & stored image '{file_meta['original_name']}' ({file_meta['file_size']} bytes) -> {analysis_id}",
            user_id=g.user["user_id"],
            ip_address=get_client_ip(),
        )

        try:
            full_path = Path(file_meta["storage_path"])
            # 1. Digital Forensics (EXIF, ELA, Compression, FFT, Residual Map)
            forensics, residual_map = run_image_forensics(full_path, analysis_id, file_meta)
            db.save_forensic_analysis(
                analysis_id=analysis_id,
                file_type=forensics["file_type"],
                mime_type=forensics["mime_type"],
                resolution=forensics["resolution"],
                sha256_hash=forensics["sha256_hash"],
                exif_metadata=forensics["exif_metadata"],
                compression_indicators=forensics["compression_indicators"],
                ela_path=forensics["ela_path"],
                forensic_notes=forensics["forensic_notes"],
            )

            with Image.open(full_path) as img:
                rgb_img = img.convert("RGB")
                # 2. AI-Generated Image Detection (EfficientNet-B0 + Grad-CAM)
                ai_res, cam_map = detection_engine.classify_ai_image(rgb_img, forensics, residual_map, analysis_id)
                # 3. Face Detection & Deepfake Classification (if face present)
                df_res = detection_engine.analyze_image_deepfake(
                    rgb_img, analysis_id, ai_prob_hint=ai_res["ai_probability"]
                )
                # 4. Generate Red-Marked visual image showing changed/suspicious areas
                red_mark_path, marked_regions = detection_engine.generate_red_mark_evidence(
                    rgb_img, cam_map, ai_res, df_res, analysis_id
                )

            # Determine clear overall verdict (Deepfake vs AI-Generated vs Real) + Real % / Fake %
            is_deepfake = bool(df_res and df_res["label"] == "Likely Deepfake")
            is_ai = ai_res["label"] == "Likely AI-Generated"
            if is_deepfake:
                overall_fake_pct = max(df_res["fake_percent"], ai_res["fake_percent"])
                overall_real_pct = round(100.0 - overall_fake_pct, 1)
                verdict_category = "Deepfake Face Detected"
                verdict_headline = f"Deepfake Detected ({overall_fake_pct}% Fake / {overall_real_pct}% Real)"
                verdict_explanation = df_res["details"]["plain_summary"]
            elif is_ai:
                overall_fake_pct = ai_res["fake_percent"]
                overall_real_pct = ai_res["real_percent"]
                verdict_category = "AI-Generated Image"
                verdict_headline = f"Created by AI ({overall_fake_pct}% Fake / {overall_real_pct}% Real)"
                verdict_explanation = ai_res["details"]["plain_summary"]
            else:
                overall_fake_pct = max(ai_res["fake_percent"], df_res["fake_percent"] if df_res else 0.0)
                overall_real_pct = round(100.0 - overall_fake_pct, 1)
                verdict_category = "Real Photo"
                verdict_headline = f"Looks Real ({overall_real_pct}% Real / {overall_fake_pct}% Fake)"
                verdict_explanation = (
                    f"This picture looks like a genuine photo ({overall_real_pct}% Real, {overall_fake_pct}% Fake). "
                    "No strong signs of AI generation or face swapping were found."
                )

            ai_res["details"]["red_mark_path"] = red_mark_path
            ai_res["details"]["marked_regions"] = marked_regions
            ai_res["details"]["overall_real_percent"] = overall_real_pct
            ai_res["details"]["overall_fake_percent"] = overall_fake_pct
            ai_res["details"]["verdict_category"] = verdict_category
            ai_res["details"]["verdict_headline"] = verdict_headline
            ai_res["details"]["verdict_explanation"] = verdict_explanation

            all_results = [ai_res] + ([df_res] if df_res else [])
            faces_count = df_res["faces_detected"] if df_res else 0

            # 4. Cybersecurity Risk Engine
            risk_profile = assess_cybersecurity_risk(
                media_type="image",
                detection_results=all_results,
                forensics=forensics,
                faces_detected=faces_count,
            )

            # Save Detection Results to DB
            db.add_detection_result(
                analysis_id=analysis_id,
                detection_type="ai_generated",
                label=ai_res["label"],
                confidence=ai_res["confidence"],
                model_name=ai_res["model_name"],
                model_version=ai_res["model_version"],
                heatmap_path=ai_res["heatmap_path"],
                risk_categories=risk_profile,
                details=ai_res["details"],
            )
            if df_res:
                db.add_detection_result(
                    analysis_id=analysis_id,
                    detection_type="deepfake",
                    label=df_res["label"],
                    confidence=df_res["confidence"],
                    model_name=df_res["model_name"],
                    model_version=df_res["model_version"],
                    heatmap_path=df_res["heatmap_path"],
                    risk_categories=risk_profile,
                    details=df_res["details"],
                )

            total_ms = (time.perf_counter() - t_start) * 1000.0
            db.complete_analysis(analysis_id, status="completed", inference_ms=total_ms)
            db.log_security_event(
                "analysis",
                f"Completed image analysis {analysis_id}: {ai_res['label']} ({round(ai_res['confidence']*100,1)}%), faces={faces_count}",
                user_id=g.user["user_id"],
                ip_address=get_client_ip(),
            )

            return jsonify(
                {
                    "status": "completed",
                    "analysis_id": analysis_id,
                    "redirect_url": url_for("results_page", analysis_id=analysis_id),
                    "inference_ms": round(total_ms, 1),
                    "ai_verdict": ai_res["label"],
                    "ai_confidence": ai_res["confidence"],
                    "faces_detected": faces_count,
                    "risk_level": risk_profile["risk_level"],
                }
            )
        except Exception as exc:
            db.complete_analysis(analysis_id, status="failed")
            db.log_security_event(
                "analysis",
                f"Image analysis failed for {analysis_id}: {exc}",
                user_id=g.user["user_id"],
                ip_address=get_client_ip(),
            )
            return jsonify({"error": f"Analysis pipeline error: {str(exc)}"}), 500

    @app.route("/api/analyze/video", methods=["POST"])
    @login_required
    def api_analyze_video():
        if Config.VIDEO_FEATURE_LOCKED:
            return jsonify(
                {
                    "error": (
                        "Video Deepfake Detection is currently locked for a future update. "
                        "Please use the Image Check feature for now."
                    ),
                    "locked": True,
                }
            ), 423

        if not verify_csrf_token():
            return jsonify({"error": "Invalid CSRF token."}), 403

        ok, retry = _enforce_rate_limit("upload_video", Config.RATE_LIMIT_UPLOAD)
        if not ok:
            return jsonify({"error": f"Rate limit exceeded. Try again in {retry}s."}), 429

        file_obj = request.files.get("file")
        valid, msg, file_meta = validate_and_store_upload(file_obj, media_type="video")
        if not valid or not file_meta:
            db.log_security_event(
                "upload_rejected",
                f"Rejected video upload ({getattr(file_obj, 'filename', 'none')}): {msg}",
                user_id=g.user["user_id"],
                ip_address=get_client_ip(),
            )
            return jsonify({"error": msg}), 400

        try:
            sample_fps = float(request.form.get("sample_fps", Config.VIDEO_DEFAULT_SAMPLE_FPS))
        except ValueError:
            sample_fps = Config.VIDEO_DEFAULT_SAMPLE_FPS

        t_start = time.perf_counter()
        analysis_id = db.create_analysis(
            user_id=g.user["user_id"],
            file_name=file_meta["original_name"],
            media_type="video",
            file_size=file_meta["file_size"],
            storage_path=file_meta["relative_path"],
        )
        db.log_security_event(
            "upload",
            f"Validated & stored video '{file_meta['original_name']}' ({file_meta['file_size']} bytes) -> {analysis_id}",
            user_id=g.user["user_id"],
            ip_address=get_client_ip(),
        )

        try:
            full_path = Path(file_meta["storage_path"])
            forensics = run_video_forensics(full_path, file_meta)
            db.save_forensic_analysis(
                analysis_id=analysis_id,
                file_type=forensics["file_type"],
                mime_type=forensics["mime_type"],
                resolution=forensics["resolution"],
                sha256_hash=forensics["sha256_hash"],
                exif_metadata=forensics["exif_metadata"],
                compression_indicators=forensics["compression_indicators"],
                ela_path=None,
                forensic_notes=forensics["forensic_notes"],
            )

            vid_res = analyze_video_deepfake(full_path, analysis_id, sample_fps=sample_fps)
            risk_profile = assess_cybersecurity_risk(
                media_type="video",
                detection_results=[vid_res],
                forensics=forensics,
                faces_detected=vid_res.get("faces_detected", 0),
            )

            db.add_detection_result(
                analysis_id=analysis_id,
                detection_type="video_deepfake",
                label=vid_res["label"],
                confidence=vid_res["confidence"],
                model_name=vid_res["model_name"],
                model_version=vid_res["model_version"],
                heatmap_path=vid_res["heatmap_path"],
                suspicious_frames=vid_res["suspicious_frames"],
                risk_categories=risk_profile,
                details=vid_res["details"],
            )

            total_ms = (time.perf_counter() - t_start) * 1000.0
            db.complete_analysis(analysis_id, status="completed", inference_ms=total_ms)
            db.log_security_event(
                "analysis",
                f"Completed video analysis {analysis_id}: {vid_res['label']} ({round(vid_res['confidence']*100,1)}%)",
                user_id=g.user["user_id"],
                ip_address=get_client_ip(),
            )
            return jsonify(
                {
                    "status": "completed",
                    "analysis_id": analysis_id,
                    "redirect_url": url_for("results_page", analysis_id=analysis_id),
                    "inference_ms": round(total_ms, 1),
                    "verdict": vid_res["label"],
                    "confidence": vid_res["confidence"],
                    "risk_level": risk_profile["risk_level"],
                }
            )
        except Exception as exc:
            db.complete_analysis(analysis_id, status="failed")
            return jsonify({"error": f"Video analysis failed: {str(exc)}"}), 500

    # ------------------------------------------------------------------
    # SECURE MEDIA SERVING, PDF REPORT & DELETION
    # ------------------------------------------------------------------
    @app.route("/media/<analysis_id>/<path:rel_path>")
    @login_required
    def serve_protected_media(analysis_id: str, rel_path: str):
        """Serve uploaded images, Grad-CAM heatmaps, ELA maps, and video frames with RBAC enforcement."""
        analysis = db.get_full_analysis(analysis_id)
        if not analysis:
            abort(404)
        if not _can_access_analysis(analysis):
            abort(403)

        # Prevent path traversal strictly
        clean_rel = rel_path.replace("\\", "/").lstrip("/")
        target = (Config.STORAGE_DIR / clean_rel).resolve()
        storage_root = Config.STORAGE_DIR.resolve()
        if not str(target).startswith(str(storage_root)) or not target.exists() or not target.is_file():
            abort(404)
        return send_file(target)

    @app.route("/reports/<analysis_id>/download")
    @login_required
    def download_pdf_report(analysis_id: str):
        analysis = db.get_full_analysis(analysis_id)
        if not analysis:
            abort(404)
        if not _can_access_analysis(analysis):
            abort(403)

        report_rel, report_full = generate_pdf_report(analysis)
        db.add_report(analysis_id, report_rel)
        db.supabase.upload_file(report_full, report_rel, "application/pdf")
        db.log_security_event(
            "report",
            f"Generated & downloaded PDF report for analysis {analysis_id}",
            user_id=g.user["user_id"],
            ip_address=get_client_ip(),
        )
        return send_file(
            io.BytesIO(report_full.read_bytes()),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"Image_Check_Report_{analysis_id[:8]}.pdf",
        )

    @app.route("/api/analyses/<analysis_id>", methods=["DELETE"])
    @login_required
    def api_delete_analysis(analysis_id: str):
        if not verify_csrf_token():
            return jsonify({"error": "Invalid CSRF token."}), 403

        analysis = db.get_full_analysis(analysis_id)
        if not analysis:
            return jsonify({"error": "Analysis not found."}), 404
        if not _can_access_analysis(analysis):
            return jsonify({"error": "Permission denied."}), 403

        deleted = db.delete_analysis(analysis_id)
        # Clean up associated files on disk safely
        if deleted:
            candidate_paths = [deleted.get("storage_path")]
            if deleted.get("forensics") and deleted["forensics"].get("ela_path"):
                candidate_paths.append(deleted["forensics"]["ela_path"])
            for r in deleted.get("results", []):
                if r.get("heatmap_path"):
                    candidate_paths.append(r["heatmap_path"])
                if r.get("details", {}).get("red_mark_path"):
                    candidate_paths.append(r["details"]["red_mark_path"])
                for f in r.get("details", {}).get("faces", []):
                    candidate_paths.extend([f.get("crop_path"), f.get("heatmap_path")])
                for sf in r.get("suspicious_frames", []):
                    candidate_paths.append(sf.get("thumbnail_path"))
            for rep in deleted.get("reports", []):
                candidate_paths.append(rep.get("storage_path"))

            storage_root = Config.STORAGE_DIR.resolve()
            for rel in candidate_paths:
                if not rel:
                    continue
                p = (Config.STORAGE_DIR / rel).resolve()
                if str(p).startswith(str(storage_root)) and p.exists():
                    try:
                        p.unlink(missing_ok=True)
                    except PermissionError:
                        pass

            db.log_security_event(
                "analysis",
                f"Deleted analysis {analysis_id} ({deleted['file_name']})",
                user_id=g.user["user_id"],
                ip_address=get_client_ip(),
            )
        return jsonify({"status": "deleted", "analysis_id": analysis_id})

    # ------------------------------------------------------------------
    # ADMIN PANEL & ADMINISTRATION APIs (Role-Based Access)
    # ------------------------------------------------------------------
    @app.route("/admin")
    @admin_required
    def admin_panel():
        log_filter = request.args.get("event_type", "all")
        stats = db.get_dashboard_stats()
        users = db.list_users()
        all_analyses = db.list_analyses(limit=50)
        logs = db.list_security_logs(event_type=log_filter, limit=100)
        models_info = detection_engine.get_model_registry_info()
        return render_template(
            "admin.html",
            stats=stats,
            users=users,
            all_analyses=all_analyses,
            logs=logs,
            log_filter=log_filter,
            models_info=models_info,
        )

    @app.route("/api/admin/users/<user_id>/role", methods=["POST"])
    @admin_required
    def api_admin_update_role(user_id: str):
        if not verify_csrf_token():
            return jsonify({"error": "Invalid CSRF token."}), 403
        data = request.get_json(silent=True) or {}
        new_role = data.get("role")
        if user_id == g.user["user_id"] and new_role != "admin":
            return jsonify({"error": "You cannot demote your own active admin account."}), 400
        if not db.update_user_role(user_id, new_role):
            return jsonify({"error": "Invalid role or user not found."}), 400
        db.log_security_event(
            "admin",
            f"Admin {g.user['email']} changed role of user {user_id} to '{new_role}'",
            user_id=g.user["user_id"],
            ip_address=get_client_ip(),
        )
        return jsonify({"status": "updated", "role": new_role})

    @app.route("/api/admin/users/<user_id>/status", methods=["POST"])
    @admin_required
    def api_admin_toggle_user(user_id: str):
        if not verify_csrf_token():
            return jsonify({"error": "Invalid CSRF token."}), 403
        data = request.get_json(silent=True) or {}
        is_active = bool(data.get("is_active", True))
        if user_id == g.user["user_id"] and not is_active:
            return jsonify({"error": "You cannot deactivate your own active admin account."}), 400
        if not db.toggle_user_active(user_id, is_active):
            return jsonify({"error": "User not found."}), 404
        db.log_security_event(
            "admin",
            f"Admin {g.user['email']} set active={is_active} for user {user_id}",
            user_id=g.user["user_id"],
            ip_address=get_client_ip(),
        )
        return jsonify({"status": "updated", "is_active": is_active})

    @app.route("/api/health")
    def api_health():
        return jsonify(
            {
                "status": "ok",
                "app": Config.APP_NAME,
                "storage_mode": "supabase" if Config.USE_SUPABASE else "sqlite_local",
                "models": detection_engine.get_model_registry_info(),
            }
        )

    # ------------------------------------------------------------------
    # ERROR HANDLERS
    # ------------------------------------------------------------------
    @app.errorhandler(403)
    def err_403(_e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def err_404(_e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(429)
    def err_429(_e):
        return render_template("errors/429.html"), 429

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="0.0.0.0", port=5000, debug=True)
