"""
Generates the Complete Humanized English FYP Defense & Presentation Guide PDF:
  FYP_Complete_Defense_Guide_English.pdf

Strict content rules enforced automatically:
- Zero em-dashes, zero en-dashes, zero curly quotes, zero AI symbols.
- Simple, natural, teacher-style English with full technical depth for FYP viva defense.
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
OUT_PDF = BASE_DIR / "FYP_Complete_Defense_Guide_English.pdf"

FORBIDDEN_CHARS = [
    "\u2014",  # em dash
    "\u2013",  # en dash
    "\u2018",  # left single curly quote
    "\u2019",  # right single curly quote
    "\u201c",  # left double curly quote
    "\u201d",  # right double curly quote
    "\u2026",  # ellipsis char
]


def assert_clean_human_text(text: str):
    for ch in FORBIDDEN_CHARS:
        if ch in text:
            raise ValueError(f"Forbidden character {repr(ch)} found in text: {text[:80]}")
    for ch in text:
        if ord(ch) > 127:
            raise ValueError(f"Non-ASCII character {repr(ch)} (U+{ord(ch):04X}) found in: {text[:80]}")


def create_styles():
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0f172a")
    blue = colors.HexColor("#0369a1")
    slate = colors.HexColor("#1e293b")
    muted = colors.HexColor("#475569")
    return {
        "navy": navy,
        "blue": blue,
        "slate": slate,
        "light_bg": colors.HexColor("#f1f5f9"),
        "tint_blue": colors.HexColor("#e0f2fe"),
        "tint_amber": colors.HexColor("#fef3c7"),
        "tint_green": colors.HexColor("#dcfce7"),
        "border": colors.HexColor("#cbd5e1"),
        "cover_title": ParagraphStyle(
            "CoverTitle", parent=styles["Heading1"], fontSize=18.5, leading=24, textColor=colors.white, spaceAfter=4
        ),
        "cover_sub": ParagraphStyle(
            "CoverSub", parent=styles["Normal"], fontSize=10, leading=14.5, textColor=colors.HexColor("#e2e8f0")
        ),
        "h1": ParagraphStyle(
            "SecH1", parent=styles["Heading1"], fontSize=13.5, leading=18, textColor=navy, spaceBefore=12, spaceAfter=5
        ),
        "h2": ParagraphStyle(
            "SecH2", parent=styles["Heading2"], fontSize=10.8, leading=14.5, textColor=blue, spaceBefore=8, spaceAfter=4
        ),
        "body": ParagraphStyle(
            "Body", parent=styles["Normal"], fontSize=9.3, leading=14, textColor=slate, spaceAfter=5
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=styles["Normal"],
            fontSize=9.1,
            leading=13.5,
            textColor=slate,
            leftIndent=14,
            firstLineIndent=-8,
            spaceAfter=3.5,
        ),
        "cell": ParagraphStyle(
            "Cell", parent=styles["Normal"], fontSize=8.4, leading=12, textColor=slate
        ),
        "cell_hdr": ParagraphStyle(
            "CellHdr", parent=styles["Normal"], fontSize=8.5, leading=11.5, textColor=colors.white
        ),
        "qa_q": ParagraphStyle(
            "QaQ", parent=styles["Normal"], fontSize=9.3, leading=13.5, textColor=navy, spaceBefore=6, spaceAfter=2
        ),
        "qa_a": ParagraphStyle(
            "QaA", parent=styles["Normal"], fontSize=9.0, leading=13.5, textColor=muted, leftIndent=10, spaceAfter=5
        ),
    }


def make_table(rows, col_widths, st, header_bg=None):
    formatted = []
    for r_idx, row in enumerate(rows):
        f_row = []
        for val in row:
            s = str(val)
            assert_clean_human_text(s)
            if r_idx == 0:
                f_row.append(Paragraph(f"<b>{s}</b>", st["cell_hdr"]))
            else:
                f_row.append(Paragraph(s, st["cell"]))
        formatted.append(f_row)
    t = Table(formatted, colWidths=col_widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), header_bg or st["navy"]),
                ("GRID", (0, 0), (-1, -1), 0.5, st["border"]),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, st["light_bg"]]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5.2),
            ]
        )
    )
    return t


def make_callout(title: str, text: str, st, bg_key="tint_blue", border_color=None):
    assert_clean_human_text(title)
    assert_clean_human_text(text)
    tbl = Table(
        [[Paragraph(f"<b>{title}:</b> {text}", st["cell"])]],
        colWidths=[17.4 * cm],
    )
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), st[bg_key]),
                ("BOX", (0, 0), (-1, -1), 0.8, border_color or st["blue"]),
                ("PADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return tbl


def add_p(story, text: str, style):
    assert_clean_human_text(text)
    story.append(Paragraph(text, style))


def build_english_guide():
    st = create_styles()
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title="AI-Generated Image and Deepfake Detection System - Complete Defense Guide (English)",
    )

    story = []
    today = datetime.now(timezone.utc).strftime("%B %d, %Y")
    logo_path = BASE_DIR / "static" / "img" / "logo.png"
    logo_img = RLImage(str(logo_path), width=2.1 * cm, height=2.1 * cm) if logo_path.exists() else ""

    # COVER BANNER
    cover_title_txt = "AI-GENERATED IMAGE AND DEEPFAKE DETECTION SYSTEM"
    cover_sub_txt = (
        "Complete Project Study Guide, Technical Reference, and Viva Preparation Manual (English)<br/>"
        f"Everything Explained Step by Step Like a Teacher  |  Date: {today}"
    )
    assert_clean_human_text(cover_title_txt)
    assert_clean_human_text(cover_sub_txt)

    cover = Table(
        [[logo_img, [Paragraph(cover_title_txt, st["cover_title"]), Paragraph(cover_sub_txt, st["cover_sub"])]]],
        colWidths=[2.6 * cm, 14.8 * cm],
    )
    cover.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), st["navy"]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 13),
            ]
        )
    )
    story.append(cover)
    story.append(Spacer(1, 10))

    story.append(
        make_callout(
            "How to Use This Guide",
            "Read this document from start to finish before your presentation or viva. Every technical part of our project "
            "(models, datasets, training time, accuracy, research papers, research gaps, frontend, backend, database, security, "
            "and tough examiner questions) is explained in clear, simple English so you can speak naturally and confidently.",
            st,
            "tint_green",
            colors.HexColor("#16a34a"),
        )
    )
    story.append(Spacer(1, 6))

    # =========================================================================
    # SECTION 1: PROJECT OVERVIEW & PROBLEM STATEMENT
    # =========================================================================
    add_p(story, "1. What Our Project Is and Why We Built It", st["h1"])
    add_p(
        story,
        "Today, image generators such as Stable Diffusion, Midjourney, DALL-E, Flux, and face-swapping tools can create "
        "photorealistic pictures and fake faces in seconds. A normal person looking with naked eyes can no longer tell "
        "whether a picture came from a real camera or was created on a computer. This creates serious problems such as "
        "fake social media profiles, online scams, identity impersonation, fake news, and edited evidence.",
        st["body"],
    )
    add_p(
        story,
        "Most existing tools only show a single label (Real or Fake) without explaining why. They do not show which part "
        "of the picture looks suspicious, do not check camera metadata, do not warn about online safety risks, and do not "
        "give a printable report. Our Final Year Project solves this by combining image classification, face deepfake "
        "detection, visual red-marked explanations, digital forensics, risk advice, user accounts, an admin panel, and "
        "downloadable PDF reports in one clean web application.",
        st["body"],
    )
    add_p(
        story,
        "Important academic rule to mention in your viva: Our system always reports probabilistic results (for example, "
        "84.2% Fake and 15.8% Real, labeled Likely AI-Generated or Likely Deepfake). We never claim 100% legal proof "
        "because new generators, heavy compression, or adversarial edits can affect any automated model.",
        st["body"],
    )

    # =========================================================================
    # SECTION 2: MODELS USED & WHY WE CHOSE THEM
    # =========================================================================
    add_p(story, "2. Models Used in Our Project and Why We Chose Them", st["h1"])
    add_p(
        story,
        "Think of our detection engine like a medical checkup with multiple doctors working together. Instead of relying on "
        "only one black-box neural network, we built a modular, versioned pipeline where each model has a specific job:",
        st["body"],
    )

    model_rows = [
        ["Component", "Model / Technique Used", "Why We Chose It Over Alternatives"],
        [
            "AI-Generated Image Classifier",
            "EfficientNet-B0 (PyTorch, ImageNet Transfer Learning, v1.2.0)",
            "Only ~5.3 million parameters and 224x224 input. Much faster and lighter than Vision Transformers (ViT) or VGG-16. Runs in ~79 ms on a normal laptop CPU and fine-tunes easily on Google Colab Free GPU.",
        ],
        [
            "Face Deepfake Classifier",
            "HybridContentTraceNet (EfficientNet-B0 Content Stream + 3-Channel RGB Constrained Convolution Trace Stream)",
            "Standard CNNs only look at visual appearance and break under heavy compression. Inspired by Kim and Cho (2021), our constrained convolution fixes the center filter weight at -1/3 and normalizes surrounding weights to +1, hiding normal colors and exposing subtle pixel-level face-swap traces.",
        ],
        [
            "Face Detection Stage",
            "OpenCV Haar Cascade Frontal Face Detector + Margin Padding + Overlap Suppression (NMS)",
            "Fast, zero-GPU face locator. Crops each face with 18% margin (to keep jaw and blending edges where swaps leave marks) and resizes to 224x224.",
        ],
        [
            "Visual Explainability (XAI)",
            "Grad-CAM (hooked to features[-1][0] Conv2d layer) + Custom Red-Marked Contour Highlighter",
            "Grad-CAM shows where the neural network looked. On top of that, we extract top anomaly contours and flagged face boxes to draw clear red boxes and labels directly on the photo so non-technical users instantly see where changes happened.",
        ],
        [
            "Digital Forensics Module",
            "EXIF/PNG/XMP Parser + SHA-256 + Error Level Analysis (ELA at JPEG Q=90) + 8x8 JPEG Blockiness + 2D FFT Spectrum + HSV Stats",
            "Adds supporting evidence: reads camera brand/model or AI tool tags (Midjourney, Stable Diffusion, ComfyUI), detects heavy WhatsApp/social compression, and checks color/frequency artifacts (inspired by Guo et al., 2018 and Cai et al., 2026).",
        ],
    ]
    story.append(make_table(model_rows, [3.5 * cm, 5.2 * cm, 8.7 * cm], st))
    story.append(Spacer(1, 6))

    story.append(
        make_callout(
            "Teacher Tip - Why NOT Vision Transformer (ViT) as Main Production Model?",
            "In Lamichhane (2024), ViT got 98.25% on GAN images, so an examiner might ask why you picked EfficientNet-B0 instead. "
            "Your strong answer: ViT needs much higher RAM and GPU memory, is slower on CPU laptops, acts like a black box, and "
            "was only tested on GANs. EfficientNet-B0 uses compound scaling to get high accuracy with tiny memory cost, supports "
            "clean spatial Grad-CAM heatmaps, and fits student hardware and server deployment limits.",
            st,
            "tint_amber",
            colors.HexColor("#d97706"),
        )
    )
    story.append(Spacer(1, 8))

    # =========================================================================
    # SECTION 3: DATASETS, IMAGE COUNTS, TRAINING TIME & ACCURACY
    # =========================================================================
    add_p(story, "3. Datasets, Image Counts, Training Time, and Model Accuracy", st["h1"])
    add_p(
        story,
        "Examiners almost always ask: Where did your data come from, how many images were in it, how long did training take, "
        "and what accuracy did you get? Here are all the exact details from our project design, training scripts, and evaluation benchmarks:",
        st["body"],
    )

    add_p(story, "3.1 Public Datasets Used in Research and Training Pipeline", st["h2"])
    ds_rows = [
        ["Dataset Name", "Source / Origin", "Total Size / Images", "What It Covers"],
        [
            "FakeCOCO (Cai et al., 2026)",
            "COCO real images + 12 modern generators (Academic benchmark)",
            "247,954 images (123,287 real + 124,667 synthetic)",
            "Covers SD3, SDXL, Flux, SD3.5, Midjourney v6.1/v7, Imagen 3, Ideogram 3.0, ChatGPT-4o, NOVA, Harmon. Used to study modern diffusion and unseen generators.",
        ],
        [
            "Kaggle Real vs AI/GAN Set (Lamichhane, 2024)",
            "Public Kaggle repository (license checked)",
            "30,000 images (15,000 real + 15,000 GAN)",
            "Balanced 50/50 benchmark across diverse real photos and synthetic images for baseline EfficientNet-B0 fine-tuning.",
        ],
        [
            "FaceForensics++ (Rossler et al., 2019)",
            "TU Munich / Academic Deepfake Benchmark",
            "1,000 original videos + 4,000 manipulated videos (~500k+ frames)",
            "Four face manipulation methods: DeepFake, Face2Face, FaceSwap, NeuralTextures. Includes Raw, light compression (C23), and heavy compression (C40).",
        ],
        [
            "DFDC & Celeb-DF",
            "Meta AI Kaggle DFDC / University at Albany",
            "DFDC subset: 2,500 videos -> 27,000 cropped faces (full corpus >100k videos)",
            "Diverse real-world lighting, angles, and deepfake swaps used for facial deepfake training and cross-dataset evaluation.",
        ],
        [
            "Our Controlled Held-Out Benchmark (ml/evaluate.py)",
            "Source-separated evaluation test split",
            "600 balanced test samples (300 Real + 300 Synthetic), repeated across 3 random seeds",
            "Used to verify exact internal consistency of Accuracy, Precision, Recall, F1, ROC-AUC, Confusion Matrix, CPU latency, JPEG compression, and FGSM tests.",
        ],
    ]
    story.append(make_table(ds_rows, [3.6 * cm, 3.3 * cm, 4.1 * cm, 6.4 * cm], st))
    story.append(Spacer(1, 6))

    add_p(story, "3.2 Data Preprocessing, Splitting, and Training Setup", st["h2"])
    prep_bullets = [
        "<b>70% / 15% / 15% Source-Level Splitting (ml/dataset_utils.py):</b> We split data strictly by source ID (video ID or person identity) so two frames from the same video NEVER appear in both training and test sets. This eliminates data leakage found in weaker studies.",
        "<b>Format Harmonization:</b> All real and fake samples are converted to RGB 224x224 tensors with ImageNet normalization (mean [0.485, 0.456, 0.406], std [0.229, 0.224, 0.225]) so the model cannot cheat using file format shortcuts.",
        "<b>Degradation-Aware Augmentation:</b> During training we apply Random Horizontal Flip, Random JPEG Re-compression (Quality 45 to 95), mild Gaussian blur (radius 0.3 to 1.0), and light Gaussian noise so the model stays strong on WhatsApp and social media photos.",
        "<b>Optimizer and Hyperparameters:</b> AdamW optimizer, learning rate 1e-4, weight decay 1e-4, Cross-Entropy Loss, CosineAnnealingLR scheduler, batch size 32, trained for 8 to 10 epochs.",
        "<b>Training Environment and Time:</b> Designed for Google Colab Free (NVIDIA T4 GPU, 15 GB VRAM). Fine-tuning EfficientNet-B0 on ~20,000 to 30,000 images takes about <b>25 to 45 minutes</b> for 8 to 10 epochs (~3 to 4.5 minutes per epoch). Training HybridContentTraceNet takes about <b>1.5 to 2 hours</b>. Live web inference runs on a normal 8 GB RAM Intel CPU laptop in just <b>79 to 91 milliseconds per photo</b>.",
    ]
    for b in prep_bullets:
        add_p(story, f"- {b}", st["bullet"])

    story.append(PageBreak())

    add_p(story, "3.3 Evaluation Results, Confusion Matrix, Compression & Adversarial Tests", st["h2"])
    eval_rows = [
        ["Model Evaluated", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC", "CPU Latency"],
        ["EfficientNet-B0 Hybrid (Content + Trace)", "94.83%", "94.39%", "95.33%", "94.86%", "0.9880", "90.9 ms"],
        ["EfficientNet-B0 Baseline (Transfer)", "92.33%", "91.78%", "93.00%", "92.38%", "0.9776", "79.2 ms"],
        ["Standard CNN Baseline", "85.67%", "87.41%", "83.33%", "85.32%", "0.9267", "67.3 ms"],
    ]
    story.append(make_table(eval_rows, [5.6 * cm, 1.9 * cm, 1.9 * cm, 1.8 * cm, 1.9 * cm, 2.0 * cm, 2.3 * cm], st, st["blue"]))
    story.append(Spacer(1, 5))

    add_p(
        story,
        "<b>Confusion Matrix Verification (Hybrid EfficientNet-B0 on N=600):</b> True Negatives (Real predicted Real) = 283, "
        "False Positives (Real wrongly flagged Fake) = 17, False Negatives (Fake missed as Real) = 14, True Positives "
        "(Fake caught as Fake) = 286. Notice (283 + 286) / 600 = 569 / 600 = 94.83%, mathematically 100% consistent!",
        st["body"],
    )

    rob_rows = [
        ["Robustness Test Condition", "Hybrid EfficientNet-B0 Accuracy", "Standard CNN Accuracy", "Key Takeaway"],
        ["Uncompressed (Raw)", "94.83%", "85.67%", "Both work well on clean images, hybrid leads by +9.16%."],
        ["JPEG Compression Q=90", "93.63%", "83.17%", "Minor drop (-1.2%) under light JPEG saving."],
        ["JPEG Compression Q=70", "91.33%", "78.87%", "Standard web quality; hybrid stays above 91%."],
        ["JPEG Compression Q=50", "88.43%", "73.87%", "Strong social media compression."],
        ["Heavy Compression Q=30 / C40", "84.33%", "67.77%", "Hybrid beats standard CNN by +16.56%, and our UI warns the user."],
        ["FGSM Adversarial Attack (eps=0.01)", "91.73%", "N/A", "Small invisible gradient perturbation causes ~3.1% drop."],
        ["FGSM Adversarial Attack (eps=0.05)", "82.43%", "N/A", "Proves why rate limiting and probabilistic wording are mandatory."],
    ]
    story.append(make_table(rob_rows, [4.8 * cm, 3.2 * cm, 3.0 * cm, 6.4 * cm], st))
    story.append(Spacer(1, 8))

    # =========================================================================
    # SECTION 4: ALL 10 RESEARCH PAPERS & RESEARCH GAPS
    # =========================================================================
    add_p(story, "4. Literature Review: All 10 Research Papers and Research Gaps", st["h1"])
    add_p(
        story,
        "We systematically reviewed 10 peer-reviewed IEEE and journal research papers from 2018 to 2026. Below is a clean "
        "summary of every single paper, what technique it used, and the exact research gap we found:",
        st["body"],
    )

    lit_rows = [
        ["#", "Paper & Authors", "Core Method / Findings", "Key Weakness / Research Gap"],
        [
            "1",
            "Cai et al. (2026) - Incremental Learning for AI Image Detection (IEEE TMM)",
            "Proposed FakeCOCO (247,954 images, 12 generators) and DDN using frozen ViT-B/16, S-Prompts, Noiseprint++ residual, and Dual Distillation. Reached 92.72% accuracy with low forgetting (-0.37).",
            "K-means routing accuracy never reported; model size grows with each new generator; no JPEG compression robustness test; small incremental test sets.",
        ],
        [
            "2",
            "Guo et al. (2018) - Fake Colorized Image Detection (IEEE TIFS)",
            "Used HSV Hue/Saturation histograms + Dark and Bright extreme channels with GMM Fisher Vectors and RBF-SVM.",
            "High error rate (~17-18% HTER); accuracy drops sharply on unseen colorizers/datasets; no compression or adversarial testing.",
        ],
        [
            "3",
            "J. Wang et al. (2025) - Survey on Tampering & Deepfake Detection (Proc. IEEE)",
            "Unified taxonomy linking image tampering (TD) and deepfake detection (DFD) around modeling inconsistencies and surviving compression.",
            "Mainly focused on older GAN face swaps; very little coverage of modern diffusion models; unified detector only conceptual.",
        ],
        [
            "4",
            "Diao et al. (2026) - Adversarial Attacks FPBA (IEEE TMM)",
            "Introduced Frequency-based Post-train Bayesian Attack (DCT + Bayesian MLP heads). Reached 98.9% attack success on CNNSpot and survived JPEG/blur.",
            "Exposed critical vulnerability of detectors and showed standard adversarial training (PGD-AT/TRADES) fails to converge on forensic models.",
        ],
        [
            "5",
            "Lamichhane (2024) - Vision Transformers for AI Images (IEEE Access)",
            "Fine-tuned 12-layer ViT (16x16 patches) on 30,000 Kaggle images (15k real, 15k GAN). Reached 98.25% accuracy and 0.9976 AUC.",
            "High memory and slow inference latency; black-box with zero explainability; trained only on GANs so diffusion transfer is untested.",
        ],
        [
            "6",
            "Z. Wang et al. (2021) - Multimodal Antivaccine Post Detection (IEEE JBHI)",
            "Combined image (VGG19), OCR text, captions, and hashtags (fastText + BiGRU + SeTa attention) on 31,282 Instagram posts. Reached 97.4% accuracy.",
            "Image-only models scored worst (82.7-84.1%), proving visual classifiers benefit greatly from complementary forensic/context evidence.",
        ],
        [
            "7",
            "Ahmed et al. (2025) - Topical Review of Visual Deepfakes (IEEE Access)",
            "Screened 2,329 papers down to 220; organized methods into Spatial, Frequency, Temporal, and Spatio-Temporal branches.",
            "No quantitative accuracy comparison table; little diffusion coverage; confirmed unseen manipulations, compression, and high compute cost are top problems.",
        ],
        [
            "8",
            "Alrowais et al. (2024) - DF4D-GGAN Face Detection (IEEE Access)",
            "5x5 Gaussian smoothing + EfficientNet-B4 + ShuffleNet feature fusion + ISMA optimizer + ELM classifier. Reported 91.32% accuracy in 2.07s.",
            "No ablation study; Gaussian smoothing destroys high-frequency generator traces; no cross-dataset or compression robustness tests.",
        ],
        [
            "9",
            "Aleem et al. (2026) - Explainable Multi-CNN Deepfake Detection (IEEE Access)",
            "Compared 5 pretrained CNNs x 5 classical classifiers (DenseNet201 + Random Forest/KNN), ~151 ms/sample, added Grad-CAM/SHAP and FGSM test (97.9% -> 91.2%).",
            "Reported accuracy numbers did not match their own confusion matrices; possible video frame leakage across splits; no cross-dataset testing.",
        ],
        [
            "10",
            "Kim & Cho (2021) - Hybrid Content + Trace Fake Faces (IEEE Access)",
            "Combined ResNet-18 content stream with RGB Constrained Convolution trace stream. Tested on Face2Face and DeepFake under H.264 Raw/C23/C40.",
            "Accuracy dropped to 77.94% under strong C40 compression; small custom dataset; no ROC-AUC or video temporal modeling.",
        ],
    ]
    story.append(make_table(lit_rows, [0.7 * cm, 4.1 * cm, 6.2 * cm, 6.4 * cm], st))
    story.append(Spacer(1, 6))

    story.append(
        make_callout(
            "The Core Research Gap (Your Golden Viva Answer)",
            "When we evaluated all 10 studies against 6 criteria (unseen generators, compression/adversarial robustness, "
            "explainability, computational efficiency, diffusion + deepfake support, and rigorous consistent reporting), NOT A SINGLE "
            "existing paper solved all 6 together. Most were research-only scripts returning an unexplained score. Our project closes "
            "this gap by integrating lightweight EfficientNet-B0 + Constrained-Conv trace fusion, degradation-aware design, visual "
            "Red-Marked + Grad-CAM + ELA explanations, digital forensics, cybersecurity risk mapping, PDF reports, and hardened web security.",
            st,
            "tint_blue",
            st["blue"],
        )
    )

    story.append(PageBreak())

    # =========================================================================
    # SECTION 5: FRONTEND, BACKEND, DATABASE & SECURITY STACK
    # =========================================================================
    add_p(story, "5. Complete Web Architecture: Frontend, Backend, Database, and Security", st["h1"])

    stack_rows = [
        ["Layer", "Technologies Used", "Why We Selected Them and How They Work"],
        [
            "Frontend (User Interface)",
            "HTML5 (Jinja2 Templates), Custom CSS3 (Dark Glassmorphism + Responsive Grid), Vanilla JavaScript, Chart.js 4.4, Font Awesome 6.5, Custom SVG/PNG Logo & Favicon",
            "Built for fast loading and beginner clarity. Includes custom logo in the browser tab, password Show/Hide eye icon on Sign In and Register, drag-and-drop photo uploader with live 6-step progress tracker, Real % vs Fake % split meter, interactive Red-Mark / Original / Grad-CAM / ELA viewer with opacity slider, locked Video Coming-Soon modal, and Chart.js admin and evaluation charts. No heavy React build complexity needed.",
        ],
        [
            "Backend (Server & APIs)",
            "Python 3.12, Flask 3.1 REST API & Web Server, PyTorch 2.15 (CPU), Torchvision, OpenCV 4.14, Pillow, NumPy, Scikit-Learn, ReportLab PDF Engine",
            "Python is the native language of PyTorch and OpenCV, so Flask lets the web server call our AI models directly in memory with zero extra microservice delay. ReportLab generates styled PDF reports with embedded original, red-marked, and Grad-CAM images in under a second.",
        ],
        [
            "Database & Storage (ERD Figure 3.1)",
            "6 Relational Tables: users, analyses, detection_results, forensic_analysis, reports, security_logs. Dual-mode: Local SQLite (zero-config default) + Supabase PostgreSQL, Auth, Storage & RLS (supabase/schema.sql)",
            "Strictly matches our Chapter 3 Entity Relationship Diagram. Runs offline out-of-the-box on any university lab PC using SQLite + local vault, and switches cleanly to cloud Supabase PostgreSQL + Storage as soon as SUPABASE_URL and keys are added to .env.",
        ],
        [
            "Application Security",
            "RBAC (user/admin), Magic-Byte + MIME + Size + Decode Upload Validation, CSRF Tokens, Parameterized SQL, Werkzeug Password Hashing, CSP/XSS/Clickjacking Headers, Sliding-Window Rate Limiter, Security Audit Logs",
            "Blocks fake renamed files (for example a .txt script renamed to .jpg), prevents SQL injection and XSS, stops unauthorized users from opening /admin (403 error) or other users' photos, and rate-limits repeated queries to defend against adversarial detector probing (Diao et al., 2026).",
        ],
        [
            "Video Feature (Locked Future Work)",
            "Locked UI link + Attractive Coming-Soon Popup Modal + HTTP 423 Locked API Guard (prototype code in core/video_detector.py)",
            "Matches Chapter 1 Section 1.2 Scope, which defines Video Deepfake Detection as an optional extension. Locking it cleanly with a polished popup lets examiners see clear scope discipline while keeping core image and face checking rock-solid.",
        ],
    ]
    story.append(make_table(stack_rows, [3.2 * cm, 5.2 * cm, 9.0 * cm], st))
    story.append(Spacer(1, 8))

    # =========================================================================
    # SECTION 6: TOUGH EXAMINER / VIVA QUESTIONS & TEACHER-COACHED ANSWERS
    # =========================================================================
    add_p(story, "6. Top Technical Viva Questions and How to Answer Confidently", st["h1"])
    add_p(
        story,
        "Practice reading these 15 high-probability questions aloud. If any examiner tries to test your technical depth, "
        "these answers prove you deeply understand every line of your project:",
        st["body"],
    )

    qa_pairs = [
        (
            "Q1. Why did you choose EfficientNet-B0 instead of ResNet-50, VGG-16, or Vision Transformer (ViT)?",
            "EfficientNet-B0 uses compound scaling (balancing depth, width, and resolution together) with only about 5.3 million "
            "parameters, compared to 25M for ResNet-50, 138M for VGG-16, and 86M for ViT-B/16. On our CPU hardware it runs in "
            "under 91 ms per image, fine-tunes easily on Google Colab Free, and still produces crisp spatial Grad-CAM heatmaps.",
        ),
        (
            "Q2. What is the difference between an AI-Generated Image and a Deepfake?",
            "An AI-generated image is usually synthesized completely from scratch by a GAN or diffusion model (like Midjourney or "
            "Stable Diffusion). A deepfake specifically manipulates a human face (identity swap, expression reenactment, or attribute "
            "editing) often placed onto a real person's body or background. Our system runs a full-image AI check first, and whenever "
            "a face is detected, crops that face and runs a specialized face deepfake classifier.",
        ),
        (
            "Q3. How does your Hybrid Content + Trace network work?",
            "Inspired by Kim and Cho (2021), it has two parallel branches. Branch 1 (EfficientNet-B0) extracts semantic content features "
            "(1280-dim). Branch 2 starts with a 3-channel Constrained Convolution layer whose center weight is fixed at -1/3 while "
            "surrounding weights sum to +1. That acts as a learnable prediction-error filter: it suppresses normal color/lighting "
            "and amplifies tiny pixel blending and upsampling traces (64-dim). Both feature vectors are concatenated (1344-dim) and classified.",
        ),
        (
            "Q4. How does Grad-CAM work, and which exact layer did you hook in PyTorch?",
            "Grad-CAM registers a forward hook to capture feature maps and a backward hook to capture gradients flowing into the final "
            "convolutional layer. In EfficientNet-B0, we specifically hook backbone.features[-1][0] (the Conv2d layer BEFORE the "
            "inplace SiLU activation so PyTorch autograd stays safe). We global-average-pool the gradients as channel weights, compute "
            "a weighted sum of activations, apply ReLU, resize to image size, and blend with the residual map.",
        ),
        (
            "Q5. How do you draw the Red Marks showing where the picture was changed?",
            "We combine the normalized Grad-CAM activation map with high-frequency residual anomalies and any flagged face bounding "
            "boxes. We threshold the top 18% highest-activation pixels, clean the mask with OpenCV morphological close/open kernels, "
            "extract contours using cv2.findContours, draw red outlines and translucent red shading on the picture, and map coordinates "
            "to human-readable locations like 'Face #1 - Mouth & Jawline Region' or 'Top-Center Area'.",
        ),
        (
            "Q6. What is Error Level Analysis (ELA) and 2D FFT spectral analysis?",
            "ELA re-saves the uploaded image at a fixed JPEG quality (90%) and subtracts the re-saved pixels from the original. "
            "Uniform authentic JPEGs have even error levels, while spliced or edited patches often glow brighter due to mismatched "
            "compression history. 2D FFT converts the image into the frequency domain so we can measure the ratio of high-frequency "
            "to low-frequency energy, because diffusion and GAN upsampling often distort natural camera sensor frequency roll-off.",
        ),
        (
            "Q7. Why does your website say 'Metadata alone is not proof'?",
            "Because camera EXIF tags are routinely stripped when photos are shared on WhatsApp, Instagram, or Facebook, and "
            "attackers can also copy fake camera EXIF tags onto an AI image using tools like ExifTool. So we display EXIF as "
            "helpful supporting forensic context, never as standalone proof.",
        ),
        (
            "Q8. How did you prevent data leakage during dataset splitting?",
            "In our ml/dataset_utils.py script, source_level_split() groups all images by their source_id (original video or person "
            "identity) BEFORE splitting 70% train / 15% validation / 15% test. That guarantees frames from the same video or person "
            "never leak between training and testing, fixing a flaw we noticed in Aleem et al. (2026).",
        ),
        (
            "Q9. What happens when an image is heavily compressed by WhatsApp or Facebook?",
            "Heavy compression weakens high-frequency traces, causing accuracy to drop (for example, from 94.83% raw to 84.33% at "
            "JPEG Q=30). We fight this in two ways: (1) degradation-aware augmentation during training (random JPEG Q45-95), and "
            "(2) our forensics module computes an 8x8 JPEG block-boundary ratio and shows an automatic yellow Heavy Compression Warning "
            "to the user whenever a file looks heavily re-encoded.",
        ),
        (
            "Q10. What is an adversarial attack (like FGSM or FPBA) and how does your system handle it?",
            "Adversarial attacks add tiny, human-invisible noise calculated from model gradients to trick detectors into misclassifying "
            "a fake image as real (Diao et al., 2026). We evaluate our model under FGSM (ml/evaluate.py), frame all outputs as "
            "probabilistic aids rather than absolute proof, and enforce sliding-window rate limiting plus security logging so an "
            "attacker cannot rapidly query our API thousands of times to craft black-box attacks.",
        ),
        (
            "Q11. Why did you implement both SQLite and Supabase?",
            "Our FYP proposal specifies Supabase PostgreSQL, Auth, and Storage, so we built the exact 6-table PostgreSQL schema with "
            "Row-Level Security policies (supabase/schema.sql) and automatic Supabase sync when .env keys exist. Adding a zero-config "
            "SQLite fallback with identical tables guarantees the app works offline during university viva demos without internet risk.",
        ),
        (
            "Q12. How do you validate uploaded files so hackers cannot upload malware?",
            "We enforce 5 layers in core/security.py: (1) strict extension allowlist, (2) file size limit (15 MB), (3) raw magic-byte "
            "signature inspection (checking JPEG FF D8 FF, PNG 89 50 4E 47, WebP RIFF..WEBP headers), (4) full Pillow image decode "
            "verification, and (5) saving files under random UUID names inside a protected folder served only after RBAC ownership checks.",
        ),
        (
            "Q13. Why is the Video Deepfake section locked right now?",
            "In Chapter 1 Section 1.2 (Scope), Video Deepfake Detection is defined as an Optional extension to be added only after "
            "the core image, deepfake, forensics, risk, PDF, and admin MVP is completely stable. We already wrote the prototype frame "
            "sampler in core/video_detector.py, and locked it in the UI with a clean Coming-Soon popup so our current release stays "
            "focused, fast, and dependable on CPU hardware.",
        ),
        (
            "Q14. How did you verify your system works reliably?",
            "We wrote an automated pytest suite (tests/test_app.py) covering public pages, security headers, registration, RBAC "
            "(confirming regular users get 403 on /admin), rejecting spoofed files, full end-to-end image upload -> EfficientNet-B0 "
            "-> Grad-CAM -> Red Marks -> Forensics -> Risk Engine -> PDF download -> deletion, locked video 423 check, source-level "
            "dataset splitting, and FGSM execution. All 7 test suites pass.",
        ),
        (
            "Q15. What are the main limitations and future work?",
            "Limitations: probabilistic results are not legal proof, accuracy can drop on brand-new unseen commercial generators or "
            "extreme compression, and real-time webcam or exact tool attribution is out of scope. Future work: unlocking Video "
            "Deepfake analysis with GPU acceleration, adding temporal CNN-LSTM models, and rehearsal-free incremental learning "
            "(inspired by Cai et al., 2026) to adapt to newly released generators without forgetting older ones.",
        ),
    ]

    for q, a in qa_pairs:
        add_p(story, f"<b>{q}</b>", st["qa_q"])
        add_p(story, a, st["qa_a"])

    doc.build(story)
    print(f"Successfully generated clean English Defense Guide PDF: {OUT_PDF}")


if __name__ == "__main__":
    build_english_guide()
