"""
Database & Storage Repository Layer (Chapter 3, Figure 3.1 ERD).
Supports:
  1. Local SQLite + Local Controlled Storage (Zero-config default)
  2. Supabase PostgreSQL + Supabase Auth + Supabase Storage (Auto-enabled via .env)
All queries are strictly parameterized to prevent SQL injection.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import requests
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class SupabaseStorageBridge:
    """Optional cloud sync to Supabase Storage & PostgREST when configured."""

    def __init__(self):
        self.enabled = Config.USE_SUPABASE
        self.url = Config.SUPABASE_URL.rstrip("/")
        self.key = Config.SUPABASE_SERVICE_ROLE_KEY or Config.SUPABASE_ANON_KEY
        self.bucket = Config.SUPABASE_STORAGE_BUCKET

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
        }

    def upload_file(self, local_path: Path, remote_path: str, content_type: str) -> Optional[str]:
        if not self.enabled or not local_path.exists():
            return None
        try:
            endpoint = f"{self.url}/storage/v1/object/{self.bucket}/{remote_path}"
            headers = {**self._headers, "Content-Type": content_type, "x-upsert": "true"}
            with open(local_path, "rb") as fh:
                resp = requests.post(endpoint, headers=headers, data=fh.read(), timeout=15)
            if resp.status_code in (200, 201):
                return f"supabase://{self.bucket}/{remote_path}"
        except Exception:
            pass
        return None

    def sync_row(self, table: str, payload: dict[str, Any]) -> bool:
        if not self.enabled:
            return False
        try:
            endpoint = f"{self.url}/rest/v1/{table}"
            headers = {
                **self._headers,
                "Content-Type": "application/json",
                "Prefer": "resolution=merge-duplicates",
            }
            resp = requests.post(endpoint, headers=headers, json=payload, timeout=10)
            return resp.status_code in (200, 201, 204)
        except Exception:
            return False


class DatabaseRepository:
    """Parameterized relational repository strictly implementing Figure 3.1 ERD."""

    def __init__(self, db_path: Optional[Path] = None):
        Config.ensure_directories()
        self.db_path = Path(db_path) if db_path else Config.SQLITE_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.supabase = SupabaseStorageBridge()
        self._init_schema()
        self._seed_default_accounts()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_schema(self):
        schema_sql = """
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user', 'admin')),
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            last_sign_in_at TEXT
        );

        CREATE TABLE IF NOT EXISTS analyses (
            analysis_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            file_name TEXT NOT NULL,
            media_type TEXT NOT NULL CHECK(media_type IN ('image', 'video')),
            file_size INTEGER NOT NULL,
            storage_path TEXT NOT NULL,
            cloud_path TEXT,
            status TEXT NOT NULL DEFAULT 'processing',
            inference_ms REAL DEFAULT 0,
            created_at TEXT NOT NULL,
            completed_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS detection_results (
            result_id TEXT PRIMARY KEY,
            analysis_id TEXT NOT NULL,
            detection_type TEXT NOT NULL CHECK(detection_type IN ('ai_generated', 'deepfake', 'video_deepfake')),
            label TEXT NOT NULL,
            confidence REAL NOT NULL,
            model_name TEXT NOT NULL,
            model_version TEXT NOT NULL,
            heatmap_path TEXT,
            suspicious_frames TEXT DEFAULT '[]',
            risk_categories TEXT DEFAULT '{}',
            details TEXT DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY (analysis_id) REFERENCES analyses(analysis_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS forensic_analysis (
            forensic_id TEXT PRIMARY KEY,
            analysis_id TEXT UNIQUE NOT NULL,
            file_type TEXT NOT NULL,
            mime_type TEXT NOT NULL,
            resolution TEXT NOT NULL,
            sha256_hash TEXT,
            exif_metadata TEXT DEFAULT '{}',
            compression_indicators TEXT DEFAULT '{}',
            ela_path TEXT,
            forensic_notes TEXT,
            FOREIGN KEY (analysis_id) REFERENCES analyses(analysis_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS reports (
            report_id TEXT PRIMARY KEY,
            analysis_id TEXT NOT NULL,
            storage_path TEXT NOT NULL,
            generated_at TEXT NOT NULL,
            FOREIGN KEY (analysis_id) REFERENCES analyses(analysis_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS security_logs (
            log_id TEXT PRIMARY KEY,
            user_id TEXT,
            event_type TEXT NOT NULL,
            description TEXT NOT NULL,
            ip_address TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL
        );

        CREATE INDEX IF NOT EXISTS idx_analyses_user ON analyses(user_id);
        CREATE INDEX IF NOT EXISTS idx_analyses_created ON analyses(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_results_analysis ON detection_results(analysis_id);
        CREATE INDEX IF NOT EXISTS idx_logs_created ON security_logs(created_at DESC);
        """
        with self._connect() as conn:
            conn.executescript(schema_sql)

    def _seed_default_accounts(self):
        """Pre-seed demo Admin and Student User accounts for immediate presentation."""
        defaults = [
            ("admin@fypdetector.edu", "Project Administrator", "Admin@1234", "admin"),
            ("user@fypdetector.edu", "Student User", "User@1234", "user"),
        ]
        with self._connect() as conn:
            for email, name, password, role in defaults:
                existing = conn.execute(
                    "SELECT user_id FROM users WHERE email = ?", (email,)
                ).fetchone()
                if not existing:
                    uid = str(uuid.uuid4())
                    conn.execute(
                        """
                        INSERT INTO users (user_id, email, full_name, password_hash, role, is_active, created_at)
                        VALUES (?, ?, ?, ?, ?, 1, ?)
                        """,
                        (uid, email, name, generate_password_hash(password), role, utc_now_iso()),
                    )

    # ------------------------------------------------------------------
    # USERS & AUTHENTICATION
    # ------------------------------------------------------------------
    def create_user(self, email: str, full_name: str, password: str, role: str = "user") -> dict[str, Any]:
        email_clean = email.strip().lower()
        user_id = str(uuid.uuid4())
        now = utc_now_iso()
        pw_hash = generate_password_hash(password)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (user_id, email, full_name, password_hash, role, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, 1, ?)
                """,
                (user_id, email_clean, full_name.strip(), pw_hash, role, now),
            )
        return self.get_user_by_id(user_id)

    def authenticate_user(self, email: str, password: str) -> Optional[dict[str, Any]]:
        email_clean = email.strip().lower()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE email = ?", (email_clean,)
            ).fetchone()
            if not row or not row["is_active"]:
                return None
            if not check_password_hash(row["password_hash"], password):
                return None
            now = utc_now_iso()
            conn.execute(
                "UPDATE users SET last_sign_in_at = ? WHERE user_id = ?",
                (now, row["user_id"]),
            )
            user = dict(row)
            user["last_sign_in_at"] = now
            user.pop("password_hash", None)
            return user

    def get_user_by_id(self, user_id: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT user_id, email, full_name, role, is_active, created_at, last_sign_in_at
                FROM users WHERE user_id = ?
                """,
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT user_id, email, full_name, role, is_active, created_at, last_sign_in_at
                FROM users WHERE email = ?
                """,
                (email.strip().lower(),),
            ).fetchone()
            return dict(row) if row else None

    def list_users(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT u.user_id, u.email, u.full_name, u.role, u.is_active,
                       u.created_at, u.last_sign_in_at,
                       COUNT(a.analysis_id) AS analysis_count
                FROM users u
                LEFT JOIN analyses a ON u.user_id = a.user_id
                GROUP BY u.user_id
                ORDER BY u.created_at DESC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def update_user_role(self, user_id: str, role: str) -> bool:
        if role not in ("user", "admin"):
            return False
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE users SET role = ? WHERE user_id = ?", (role, user_id)
            )
            return cur.rowcount > 0

    def toggle_user_active(self, user_id: str, is_active: bool) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE users SET is_active = ? WHERE user_id = ?",
                (1 if is_active else 0, user_id),
            )
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # ANALYSES, DETECTION RESULTS, FORENSICS & REPORTS
    # ------------------------------------------------------------------
    def create_analysis(
        self,
        user_id: str,
        file_name: str,
        media_type: str,
        file_size: int,
        storage_path: str,
        cloud_path: Optional[str] = None,
    ) -> str:
        analysis_id = str(uuid.uuid4())
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO analyses
                (analysis_id, user_id, file_name, media_type, file_size, storage_path, cloud_path, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'processing', ?)
                """,
                (analysis_id, user_id, file_name, media_type, file_size, storage_path, cloud_path, now),
            )
        return analysis_id

    def complete_analysis(self, analysis_id: str, status: str = "completed", inference_ms: float = 0.0):
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE analyses
                SET status = ?, inference_ms = ?, completed_at = ?
                WHERE analysis_id = ?
                """,
                (status, round(inference_ms, 2), utc_now_iso(), analysis_id),
            )

    def add_detection_result(
        self,
        analysis_id: str,
        detection_type: str,
        label: str,
        confidence: float,
        model_name: str,
        model_version: str,
        heatmap_path: Optional[str] = None,
        suspicious_frames: Optional[list[dict[str, Any]]] = None,
        risk_categories: Optional[dict[str, Any]] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> str:
        result_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO detection_results
                (result_id, analysis_id, detection_type, label, confidence, model_name, model_version,
                 heatmap_path, suspicious_frames, risk_categories, details, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result_id,
                    analysis_id,
                    detection_type,
                    label,
                    float(confidence),
                    model_name,
                    model_version,
                    heatmap_path,
                    json.dumps(suspicious_frames or []),
                    json.dumps(risk_categories or {}),
                    json.dumps(details or {}),
                    utc_now_iso(),
                ),
            )
        return result_id

    def save_forensic_analysis(
        self,
        analysis_id: str,
        file_type: str,
        mime_type: str,
        resolution: str,
        sha256_hash: str,
        exif_metadata: dict[str, Any],
        compression_indicators: dict[str, Any],
        ela_path: Optional[str],
        forensic_notes: str,
    ) -> str:
        forensic_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO forensic_analysis
                (forensic_id, analysis_id, file_type, mime_type, resolution, sha256_hash,
                 exif_metadata, compression_indicators, ela_path, forensic_notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    forensic_id,
                    analysis_id,
                    file_type,
                    mime_type,
                    resolution,
                    sha256_hash,
                    json.dumps(exif_metadata),
                    json.dumps(compression_indicators),
                    ela_path,
                    forensic_notes,
                ),
            )
        return forensic_id

    def add_report(self, analysis_id: str, storage_path: str) -> str:
        report_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO reports (report_id, analysis_id, storage_path, generated_at)
                VALUES (?, ?, ?, ?)
                """,
                (report_id, analysis_id, storage_path, utc_now_iso()),
            )
        return report_id

    def get_full_analysis(self, analysis_id: str) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            a_row = conn.execute(
                """
                SELECT a.*, u.email AS user_email, u.full_name AS user_name
                FROM analyses a
                JOIN users u ON a.user_id = u.user_id
                WHERE a.analysis_id = ?
                """,
                (analysis_id,),
            ).fetchone()
            if not a_row:
                return None

            analysis = dict(a_row)

            res_rows = conn.execute(
                "SELECT * FROM detection_results WHERE analysis_id = ? ORDER BY created_at ASC",
                (analysis_id,),
            ).fetchall()
            results = []
            for r in res_rows:
                d = dict(r)
                d["suspicious_frames"] = json.loads(d.get("suspicious_frames") or "[]")
                d["risk_categories"] = json.loads(d.get("risk_categories") or "{}")
                d["details"] = json.loads(d.get("details") or "{}")
                results.append(d)
            analysis["results"] = results

            f_row = conn.execute(
                "SELECT * FROM forensic_analysis WHERE analysis_id = ?",
                (analysis_id,),
            ).fetchone()
            if f_row:
                f_dict = dict(f_row)
                f_dict["exif_metadata"] = json.loads(f_dict.get("exif_metadata") or "{}")
                f_dict["compression_indicators"] = json.loads(f_dict.get("compression_indicators") or "{}")
                analysis["forensics"] = f_dict
            else:
                analysis["forensics"] = None

            rep_rows = conn.execute(
                "SELECT * FROM reports WHERE analysis_id = ? ORDER BY generated_at DESC",
                (analysis_id,),
            ).fetchall()
            analysis["reports"] = [dict(r) for r in rep_rows]
            return analysis

    def list_analyses(
        self,
        user_id: Optional[str] = None,
        media_type: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        query = """
            SELECT a.*, u.email AS user_email, u.full_name AS user_name,
                   (SELECT label FROM detection_results dr WHERE dr.analysis_id = a.analysis_id ORDER BY dr.confidence DESC LIMIT 1) AS primary_label,
                   (SELECT MAX(confidence) FROM detection_results dr WHERE dr.analysis_id = a.analysis_id) AS max_confidence,
                   (SELECT detection_type FROM detection_results dr WHERE dr.analysis_id = a.analysis_id ORDER BY dr.confidence DESC LIMIT 1) AS primary_type
            FROM analyses a
            JOIN users u ON a.user_id = u.user_id
            WHERE 1=1
        """
        params: list[Any] = []
        if user_id:
            query += " AND a.user_id = ?"
            params.append(user_id)
        if media_type in ("image", "video"):
            query += " AND a.media_type = ?"
            params.append(media_type)
        if search:
            query += " AND (a.file_name LIKE ? OR a.analysis_id LIKE ? OR u.email LIKE ?)"
            like = f"%{search.strip()}%"
            params.extend([like, like, like])

        query += " ORDER BY a.created_at DESC LIMIT ?"
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def delete_analysis(self, analysis_id: str) -> Optional[dict[str, Any]]:
        full = self.get_full_analysis(analysis_id)
        if not full:
            return None
        with self._connect() as conn:
            conn.execute("DELETE FROM analyses WHERE analysis_id = ?", (analysis_id,))
        return full

    # ------------------------------------------------------------------
    # SECURITY LOGS & ADMIN STATISTICS
    # ------------------------------------------------------------------
    def log_security_event(
        self,
        event_type: str,
        description: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> str:
        log_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO security_logs (log_id, user_id, event_type, description, ip_address, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (log_id, user_id, event_type, description, ip_address or "127.0.0.1", utc_now_iso()),
            )
        return log_id

    def list_security_logs(self, event_type: Optional[str] = None, limit: int = 150) -> list[dict[str, Any]]:
        query = """
            SELECT l.*, u.email AS user_email, u.full_name AS user_name
            FROM security_logs l
            LEFT JOIN users u ON l.user_id = u.user_id
            WHERE 1=1
        """
        params: list[Any] = []
        if event_type and event_type != "all":
            query += " AND l.event_type = ?"
            params.append(event_type)
        query += " ORDER BY l.created_at DESC LIMIT ?"
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def get_dashboard_stats(self, user_id: Optional[str] = None) -> dict[str, Any]:
        where = "WHERE a.user_id = ?" if user_id else ""
        params = (user_id,) if user_id else ()
        with self._connect() as conn:
            total_analyses = conn.execute(
                f"SELECT COUNT(*) FROM analyses a {where}", params
            ).fetchone()[0]
            image_count = conn.execute(
                f"SELECT COUNT(*) FROM analyses a {where + (' AND ' if where else 'WHERE ')} a.media_type = 'image'",
                params,
            ).fetchone()[0]
            video_count = conn.execute(
                f"SELECT COUNT(*) FROM analyses a {where + (' AND ' if where else 'WHERE ')} a.media_type = 'video'",
                params,
            ).fetchone()[0]
            flagged_count = conn.execute(
                f"""
                SELECT COUNT(DISTINCT a.analysis_id)
                FROM analyses a
                JOIN detection_results dr ON dr.analysis_id = a.analysis_id
                {where + (' AND ' if where else 'WHERE ')}
                (dr.label LIKE 'Likely AI%' OR dr.label LIKE 'Likely Deepfake%')
                """,
                params,
            ).fetchone()[0]
            avg_ms = conn.execute(
                f"SELECT AVG(inference_ms) FROM analyses a {where}", params
            ).fetchone()[0] or 0.0
            total_reports = conn.execute(
                f"""
                SELECT COUNT(*) FROM reports r
                JOIN analyses a ON a.analysis_id = r.analysis_id
                {where}
                """,
                params,
            ).fetchone()[0]

            # Admin-only global counts
            total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            total_logs = conn.execute("SELECT COUNT(*) FROM security_logs").fetchone()[0]
            rejected_uploads = conn.execute(
                "SELECT COUNT(*) FROM security_logs WHERE event_type IN ('upload_rejected', 'rate_limit')"
            ).fetchone()[0]

            # Daily trend (last 7 days of activity)
            daily_rows = conn.execute(
                f"""
                SELECT substr(a.created_at, 1, 10) AS day, COUNT(*) AS cnt
                FROM analyses a
                {where}
                GROUP BY day
                ORDER BY day DESC
                LIMIT 7
                """,
                params,
            ).fetchall()

            return {
                "total_analyses": total_analyses,
                "image_count": image_count,
                "video_count": video_count,
                "flagged_count": flagged_count,
                "likely_real_count": max(0, total_analyses - flagged_count),
                "avg_inference_ms": round(avg_ms, 1),
                "total_reports": total_reports,
                "total_users": total_users,
                "total_logs": total_logs,
                "rejected_uploads": rejected_uploads,
                "daily_trend": [dict(r) for r in reversed(daily_rows)],
            }
