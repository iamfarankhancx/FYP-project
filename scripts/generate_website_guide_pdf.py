"""
Generates a complete, nicely styled Page-by-Page Website Guide PDF:
  d:\FYP project\Project_Website_Guide.pdf

Explains every page of the AI-Generated Image & Deepfake Detection System:
what is shown on each page, why each section/message is written there,
how beginners use it, and how it maps to the university FYP objectives.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_PDF = BASE_DIR / "Project_Website_Guide.pdf"


def build_website_guide():
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title="AI-Generated Image & Deepfake Detection System — Complete Website Page-by-Page Guide",
    )

    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0f172a")
    cyan = colors.HexColor("#0284c7")
    indigo = colors.HexColor("#4338ca")
    slate = colors.HexColor("#334155")
    muted = colors.HexColor("#475569")
    light_bg = colors.HexColor("#f1f5f9")
    border = colors.HexColor("#cbd5e1")
    tint_cyan = colors.HexColor("#e0f2fe")
    tint_amber = colors.HexColor("#fef3c7")

    cover_title = ParagraphStyle(
        "CoverTitle",
        parent=styles["Heading1"],
        fontSize=20,
        leading=25,
        textColor=colors.white,
        spaceAfter=4,
    )
    cover_sub = ParagraphStyle(
        "CoverSub",
        parent=styles["Normal"],
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor("#cbd5e1"),
    )
    h1 = ParagraphStyle(
        "PageH1",
        parent=styles["Heading1"],
        fontSize=14,
        leading=18,
        textColor=navy,
        spaceBefore=12,
        spaceAfter=6,
    )
    h2 = ParagraphStyle(
        "SubH2",
        parent=styles["Heading2"],
        fontSize=11,
        leading=14,
        textColor=cyan,
        spaceBefore=8,
        spaceAfter=4,
    )
    body = ParagraphStyle(
        "BodyText",
        parent=styles["Normal"],
        fontSize=9.4,
        leading=14,
        textColor=slate,
        spaceAfter=5,
    )
    bullet = ParagraphStyle(
        "BulletText",
        parent=styles["Normal"],
        fontSize=9.1,
        leading=13.5,
        textColor=slate,
        leftIndent=14,
        firstLineIndent=-8,
        spaceAfter=3.5,
    )
    box_style = ParagraphStyle(
        "BoxText",
        parent=styles["Normal"],
        fontSize=8.8,
        leading=13,
        textColor=navy,
    )

    def add_section_card(page_num: str, page_name: str, route: str, purpose: str, what_is_inside: list[tuple[str, str]], why_written: str):
        # Banner for each website page
        hdr = Table(
            [
                [
                    Paragraph(f"<b>{page_num}. {page_name}</b>", ParagraphStyle("TH", parent=body, fontSize=11.5, textColor=colors.white)),
                    Paragraph(f"<b>URL: {route}</b>", ParagraphStyle("TR", parent=body, fontSize=9, textColor=colors.HexColor("#bae6fd"), alignment=2)),
                ]
            ],
            colWidths=[12.4 * cm, 5.0 * cm],
        )
        hdr.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), navy),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("PADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        story.append(hdr)
        story.append(Spacer(1, 5))

        story.append(Paragraph(f"<b>What This Page Is For:</b> {purpose}", body))
        story.append(Paragraph("<b>Sections &amp; Elements Shown on This Page:</b>", h2))

        rows = [["Element / Section on Page", "What It Does & Why It Is Written There"]]
        for label, desc in what_is_inside:
            rows.append([Paragraph(f"<b>{label}</b>", box_style), Paragraph(desc, box_style)])

        tbl = Table(rows, colWidths=[5.2 * cm, 12.2 * cm])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), cyan),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 8.8),
                    ("GRID", (0, 0), (-1, -1), 0.5, border),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5.5),
                ]
            )
        )
        story.append(tbl)
        story.append(Spacer(1, 5))

        why_box = Table(
            [[Paragraph(f"<b>Why We Included This Page in Our FYP:</b> {why_written}", box_style)]],
            colWidths=[17.4 * cm],
        )
        why_box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), tint_cyan),
                    ("BOX", (0, 0), (-1, -1), 0.7, cyan),
                    ("PADDING", (0, 0), (-1, -1), 6.5),
                ]
            )
        )
        story.append(why_box)
        story.append(Spacer(1, 11))

    story = []

    # =========================================================================
    # COVER / OVERVIEW HEADER
    # =========================================================================
    logo_path = BASE_DIR / "static" / "img" / "logo.png"
    logo_img = RLImage(str(logo_path), width=2.2 * cm, height=2.2 * cm) if logo_path.exists() else ""
    today = datetime.now(timezone.utc).strftime("%B %d, %Y")

    cover_tbl = Table(
        [
            [
                logo_img,
                [
                    Paragraph("AI-GENERATED IMAGE &amp; DEEPFAKE DETECTION SYSTEM", cover_title),
                    Paragraph(
                        f"Complete Website Page-by-Page Explanation &amp; User Guide<br/>"
                        f"University Final Year Project Documentation  |  Prepared: {today}",
                        cover_sub,
                    ),
                ],
            ]
        ],
        colWidths=[2.8 * cm, 14.6 * cm],
    )
    cover_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), navy),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )
    story.append(cover_tbl)
    story.append(Spacer(1, 10))

    story.append(Paragraph("Project Summary", h1))
    story.append(
        Paragraph(
            "This guide explains every single page of our Final Year Project web application, the "
            "<b>AI-Generated Image &amp; Deepfake Detection System</b>. It is written in simple, everyday English "
            "so any new user, student, or project examiner can immediately understand what each page does, "
            "why every heading and warning is written there, and how to demonstrate the complete system from start to finish.",
            body,
        )
    )

    quick_rows = [
        ["Project Name", "AI-Generated Image & Deepfake Detection System (Short Navbar Title: Deepfake & Image Detector)"],
        ["Website Address (Local)", "http://127.0.0.1:5000 (started via run.bat or python app.py)"],
        ["Custom Logo & Favicon", "Shield + Verification Eye SVG/PNG logo displayed in the browser tab (HTTP link) and top navigation bar"],
        ["Demo Admin Login", "admin@fypdetector.edu  /  Admin@1234"],
        ["Demo Regular User Login", "user@fypdetector.edu  /  User@1234"],
        ["Core Technologies", "Python Flask, PyTorch (EfficientNet-B0 + Constrained-Conv Hybrid Net), OpenCV, Pillow, ReportLab PDF, Chart.js, SQLite + Supabase PostgreSQL Schema"],
    ]
    t_quick = Table(quick_rows, colWidths=[4.8 * cm, 12.6 * cm])
    t_quick.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), light_bg),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.6),
                ("TEXTCOLOR", (0, 0), (-1, -1), slate),
                ("GRID", (0, 0), (-1, -1), 0.5, border),
                ("PADDING", (0, 0), (-1, -1), 5.5),
            ]
        )
    )
    story.append(t_quick)
    story.append(Spacer(1, 10))

    # =========================================================================
    # PAGE 1: NAVIGATION BAR & HOME PAGE
    # =========================================================================
    add_section_card(
        "Page 1",
        "Home Page & Top Navigation Bar",
        "/",
        "The Home Page is the welcome screen that introduces visitors to the system in plain language and shows live usage numbers.",
        [
            ("Top Navigation Bar & Project Logo", "Displays our custom Shield-Eye logo (also shown in the browser tab favicon), the project title, and clean links: Home, How It Works, Dashboard, Check Image, locked Check Video, Past Checks, Admin Panel (admins only), and Sign In / Log Out."),
            ("Main Headline & Call-to-Action Buttons", "Clearly states 'Check if a Picture is Real, Computer-Made, or a Deepfake' so a first-time user instantly knows the website's purpose without technical confusion."),
            ("5-Step Preview Box", "Shows the exact journey a photo takes: Safe File Check -> Real % vs Fake % Score -> Face Deepfake Check -> Red Marks on Changed Spots -> Download PDF Report."),
            ("Live Counter Cards (4 KPIs)", "Automatically counts total pictures checked, how many were marked fake/edited, average scan speed in milliseconds, and total PDF reports saved."),
            ("6 Feature Cards & Disclaimer Banner", "Explains each feature in simple words and reminds users at the bottom that results are estimated probabilities rather than legal proof (matching Chapter 1 ethics rules)."),
        ],
        "Provides an inviting, beginner-friendly starting point while transparently communicating both capabilities and ethical limitations right up front.",
    )

    # =========================================================================
    # PAGE 2: SIGN IN & CREATE ACCOUNT PAGES
    # =========================================================================
    add_section_card(
        "Page 2",
        "Sign In & Create Account Pages",
        "/login  &  /register",
        "Protects user uploads and keeps every user's checked photos and PDF reports private to their own account.",
        [
            ("Project Logo Header", "Displays our custom logo above the form for visual identity and trust."),
            ("Email & Password Inputs with Eye Icon", "Inside every password box, an interactive Eye Button lets the user click to show or hide the password they typed, preventing typing mistakes."),
            ("Password Strength Meter (Register Page)", "Live color bar (Weak / Medium / Strong) encourages users to choose at least 8 characters with letters, numbers, and symbols."),
            ("One-Click Demo Login Card (Sign In Page)", "Includes two quick buttons (Admin Account and Regular User) so university examiners or students can test both user roles in one click during a live demo."),
            ("Security Protections Behind the Form", "Includes hidden CSRF security tokens, password hashing (never stored in plain text), and login rate limiting to block brute-force password guessing."),
        ],
        "Fulfills FYP Objective 8 (user registration, login, role-based access control, and security logging) while keeping login effortless with the password eye toggle.",
    )

    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: USER DASHBOARD
    # =========================================================================
    add_section_card(
        "Page 3",
        "User Dashboard",
        "/dashboard",
        "A personal home hub shown right after logging in, giving the user a quick summary of their past photo checks.",
        [
            ("Welcome Banner & Quick Buttons", "Greets the user by name with direct buttons to 'Check a New Picture' or see the 'Check Video (Coming Soon)' notice."),
            ("4 Personal Summary Cards", "Shows Total Pictures Checked, Found Fake / Edited, Looked Real, and PDF Reports Downloaded for that logged-in user only."),
            ("Your Recent Checks Table", "Lists the 6 most recent pictures checked by the user with file name, Real/Fake badge, confidence %, and an 'Open Result' button."),
            ("Real vs Fake Donut Chart", "A clean Chart.js visual ring showing the user's ratio of Real vs Fake pictures at a glance."),
            ("Quick Shortcuts Card", "One-click links to upload a photo, view the Video Coming-Soon popup, or download this Website Guide PDF."),
        ],
        "Gives logged-in users an organized personal workspace rather than dropping them onto an empty upload box.",
    )

    # =========================================================================
    # PAGE 4: CHECK AN IMAGE PAGE
    # =========================================================================
    add_section_card(
        "Page 4",
        "Check an Image Page",
        "/analyze/image",
        "Where users upload a photo from their computer or phone to check if it is Real, AI-Generated, or a Face Deepfake.",
        [
            ("Drag-and-Drop Upload Box", "Users can drag a photo straight into the dashed box or click to browse. Supports JPG, JPEG, PNG, WEBP, BMP, and TIFF up to 15 MB."),
            ("Instant Local Preview", "Before uploading, the selected photo appears right inside the page with its filename and file size so the user can confirm they picked the right picture."),
            ("Security Validation Rules", "The server checks the file extension, true magic bytes (real file signature), file size, and decodes the image. Fake renamed files (like a .txt file renamed to .jpg) are rejected and logged."),
            ("Live 6-Step Progress Checklist", "When the user clicks 'Start Checking Picture', the 6 steps on the right light up one by one: Safe File Check -> Camera & Compression -> Real vs AI Check -> Face Deepfake Check -> Red Mark & Heat Map -> Safety Tips & PDF."),
        ],
        "Directly implements the UML Activity Diagram (Figure 3.3) and Detection Flowchart (Figure 3.4) while making the scanning process visual and easy to follow.",
    )

    # =========================================================================
    # PAGE 5: RESULTS PAGE (MOST IMPORTANT PAGE)
    # =========================================================================
    add_section_card(
        "Page 5",
        "Picture Check Results Page (Red Marks, Real % vs Fake % & Report)",
        "/results/<analysis_id>",
        "The core results screen that explains clearly whether the picture is Real, AI-Generated, or a Deepfake, shows exact Real % vs Fake %, and marks altered areas in red.",
        [
            ("Final Result Banner + Real % vs Fake % Split Bar", "Clearly states the verdict ('Real Photo', 'AI-Generated Image', or 'Deepfake Face Detected') alongside large green Real % and red Fake % boxes plus a dual-color progress bar."),
            ("Where Was This Picture Changed? (Red-Marked Image)", "Shown immediately by default! Draws clear red boxes, red outlines, and translucent red shading right onto the picture to show which face or region looks changed or computer-made."),
            ("Interactive View Switcher & Strength Slider", "Users can switch with one click between: (1) Red Marks, (2) Original Photo, (3) Heat Map (Grad-CAM), and (4) Edit Map (ELA), and adjust overlay opacity from 0% to 100%."),
            ("Exact Changed Spots List", "Plain-English bullet list naming every marked location (e.g., 'Face #1 - Mouth & Jawline Region' or 'Top-Center Area') along with its signal strength."),
            ("AI-Made & Face Deepfake Breakdown Cards", "Shows separate Real % vs Fake % bars for full-image AI generation and for each detected face (with cropped face + face heat map side-by-side)."),
            ("Picture & Camera Details (Digital Forensics)", "Lists format, dimensions, file size, SHA-256 fingerprint, EXIF camera make/model, any AI software tags found in file headers, and heavy-compression warnings — plus a clear note that missing EXIF alone is not proof."),
            ("Safety & Misuse Warnings + Download PDF Button", "Explains potential real-world risks (fake profiles, scams, disinformation, identity spoofing) with practical next steps and a 1-click 'Download PDF Report' button."),
        ],
        "Solves the biggest weakness in existing black-box detectors (Chapter 2, Issue 5): instead of a single confusing number, users get exact Real vs Fake %, plain verdicts, red visual proof of where changes happened, forensic metadata, safety advice, and a printable PDF.",
    )

    story.append(PageBreak())

    # =========================================================================
    # PAGE 6: LOCKED VIDEO CHECKING FEATURE & POPUP
    # =========================================================================
    add_section_card(
        "Page 6",
        "Locked Video Check Feature & Coming-Soon Popup",
        "/analyze/video  &  Popup Modal",
        "Clearly informs users that Video Deepfake Checking is locked for now and planned as a future release.",
        [
            ("Locked Navigation Link", "The 'Check Video' link in the top navigation bar and dashboard displays a golden lock icon so users know it is a planned future feature."),
            ("Interactive Coming-Soon Popup Modal", "Clicking 'Check Video' anywhere opens an attractive modal dialog explaining that our team is currently focusing on accurate Image & Face checking and will unlock video analysis in a future update."),
            ("Direct URL Protection & Locked Page", "If someone manually types /analyze/video in the address bar, they see a neat Locked Feature page listing planned future capabilities and a button back to Image Check. The video upload API also returns HTTP 423 Locked."),
        ],
        "Matches Chapter 1 Section 1.2 (Scope), where Video Deepfake Detection is explicitly defined as an Optional / Future Extension once core image & deepfake features are complete.",
    )

    # =========================================================================
    # PAGE 7: PAST CHECKS (HISTORY) PAGE
    # =========================================================================
    add_section_card(
        "Page 7",
        "Past Checks (History) Page",
        "/history",
        "Lets each user search, review, re-download PDF reports for, or permanently delete their earlier picture checks.",
        [
            ("Search Bar", "Filters saved history by picture filename or short Report ID."),
            ("Saved Checks Table", "Shows Report #, Picture Name, Result badge (Real / AI / Deepfake), Confidence %, Scan Speed, Date, and quick icon buttons."),
            ("Row Actions (View, PDF, Delete)", "Eye icon re-opens the full Results page with red marks; PDF icon downloads a fresh forensic report; Trash icon permanently removes the database record and stored image files."),
        ],
        "Provides user privacy control (users can delete sensitive uploaded photos anytime) and meets Objective 8 (analysis history).",
    )

    # =========================================================================
    # PAGE 8: HOW IT WORKS & TEST RESULTS PAGE
    # =========================================================================
    add_section_card(
        "Page 8",
        "How It Works & Accuracy Results Page",
        "/about",
        "Explains the project methodology in beginner-friendly language and presents academic model evaluation metrics for FYP examiners.",
        [
            ("Simple 3-Step Visual Guide", "Explains in 3 short cards how pixels, faces, and red marks work without heavy math jargon."),
            ("Active Detection Models Table", "Lists the exact versioned models currently running (EfficientNet-B0-ForensicHybrid v1.2.0 and EfficientNet-B0-FaceTrace v1.2.0) and hardware device (CPU/GPU)."),
            ("Model Benchmark Metrics Table", "Displays Accuracy, Precision, Recall, F1-Score, ROC-AUC, and inference speed (ms) comparing our Hybrid model against EfficientNet-B0 Baseline and Standard CNN."),
            ("Confusion Matrix & Robustness Charts", "Shows exact True Negative / False Positive / False Negative / True Positive counts plus Chart.js graphs testing accuracy under JPEG compression (Q90 -> Q30) and FGSM pixel perturbations."),
            ("Website Guide PDF Button", "Allows students or instructors to download this exact page-by-page Website Guide PDF directly from the site."),
        ],
        "Fulfills Objective 11 and Chapter 2 Solutions 3, 4, 7, and 8 (transparent multi-metric evaluation, compression tests, and adversarial testing).",
    )

    story.append(PageBreak())

    # =========================================================================
    # PAGE 9: ADMIN PANEL
    # =========================================================================
    add_section_card(
        "Page 9",
        "Admin Panel (Administrators Only)",
        "/admin",
        "A role-protected management center accessible only to accounts with the 'admin' role (regular users receive a 403 Access Restricted page).",
        [
            ("Platform-Wide KPI Cards & Charts", "Displays total registered users, total pictures checked across the whole platform, overall fake detection rate, total security log entries, daily check bar chart, and Real vs Fake donut chart."),
            ("Tab 1 — Manage Users & Roles", "Lists every account with check count and last login time. Admins can promote a user to Admin, change role back to User, or Disable/Enable an account."),
            ("Tab 2 — All Checks", "Lets administrators inspect or delete any uploaded picture check across all accounts."),
            ("Tab 3 — Security Logs", "Filterable audit trail recording Sign In attempts, Accepted Uploads, Blocked Fake Files, Image Checks, PDF Downloads, Admin Role Changes, and Rate Limit alerts with IP addresses and timestamps."),
            ("Tab 4 — Active Models", "Shows registered model versions and whether custom fine-tuned checkpoints are loaded."),
        ],
        "Fulfills Objective 10 (administrator interface for managing users, viewing all analyses, platform statistics, and security logs).",
    )

    # =========================================================================
    # TECHNICAL & DATABASE OVERVIEW APPENDIX
    # =========================================================================
    story.append(Paragraph("Database &amp; Security Architecture Summary", h1))
    story.append(
        Paragraph(
            "Behind the simple interface, the application strictly follows the Chapter 3 Entity Relationship Diagram (Figure 3.1) "
            "and Application Security checklist (Table 1.1 Row 8):",
            body,
        )
    )

    arch_bullets = [
        "<b>6 Relational Database Tables:</b> <i>users</i>, <i>analyses</i>, <i>detection_results</i>, <i>forensic_analysis</i>, <i>reports</i>, and <i>security_logs</i> — works out of the box with local SQLite and includes a ready-to-run Supabase PostgreSQL + RLS SQL schema in <i>supabase/schema.sql</i>.",
        "<b>End-to-End Application Security:</b> Parameterized SQL queries (no SQL injection), CSRF token verification on every form and API call, magic-byte file verification, safe random stored filenames (no path traversal), XSS Content-Security-Policy headers, password hashing, and sliding-window rate limiting.",
        "<b>Training &amp; Evaluation Scripts:</b> Complete PyTorch scripts are included in the <i>ml/</i> folder (<i>dataset_utils.py</i> with source-level splitting and JPEG degradation augmentation, <i>train_efficientnet.py</i>, <i>train_deepfake.py</i>, and <i>evaluate.py</i>).",
        "<b>Demo Samples Included:</b> Two ready-to-test sample images sit inside <i>demo_samples/</i> (<i>sample_authentic_camera.jpg</i> and <i>sample_ai_generated.png</i>) so you can demonstrate both Real and AI-Generated results live during your FYP presentation.",
    ]
    for b in arch_bullets:
        story.append(Paragraph(f"• {b}", bullet))

    story.append(Spacer(1, 10))
    closing_box = Table(
        [
            [
                Paragraph(
                    "<b>Tip for Your University Viva / Presentation:</b> Start on the Home page to explain the problem, "
                    "log in using the 1-click Admin Demo button (demonstrating the Password Eye icon), click 'Check Video' to show the "
                    "planned Future Work popup, then open 'Check Image' and upload both demo samples to show Real % vs Fake %, "
                    "Red-Marked Changed Areas, Camera Info, PDF Download, and finally open 'How It Works' and 'Admin Panel' to show evaluation charts and security logs.",
                    box_style,
                )
            ]
        ],
        colWidths=[17.4 * cm],
    )
    closing_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), tint_amber),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#d97706")),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(closing_box)

    doc.build(story)
    print(f"Generated complete website guide PDF: {OUT_PDF}")


if __name__ == "__main__":
    build_website_guide()
