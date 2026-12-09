"""
Generates the Complete Humanized Roman Urdu FYP Defense & Presentation Guide PDF:
  FYP_Complete_Defense_Guide_Roman_Urdu.pdf

Strict content rules enforced automatically:
- Zero em-dashes, zero en-dashes, zero curly quotes, zero non-ASCII symbols.
- Simple, natural teacher-style Roman Urdu with full technical depth for FYP presentation and viva.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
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

from scripts.generate_defense_guide_en import (
    BASE_DIR,
    add_p,
    assert_clean_human_text,
    create_styles,
    make_callout,
    make_table,
)

OUT_PDF = BASE_DIR / "FYP_Complete_Defense_Guide_Roman_Urdu.pdf"


def build_roman_urdu_guide():
    st = create_styles()
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title="AI-Generated Image and Deepfake Detection System - Complete Defense Guide (Roman Urdu)",
    )

    story = []
    today = datetime.now(timezone.utc).strftime("%B %d, %Y")
    logo_path = BASE_DIR / "static" / "img" / "logo.png"
    logo_img = RLImage(str(logo_path), width=2.1 * cm, height=2.1 * cm) if logo_path.exists() else ""

    # COVER BANNER
    cover_title_txt = "AI-GENERATED IMAGE AND DEEPFAKE DETECTION SYSTEM"
    cover_sub_txt = (
        "Mukammal Project Guide, Technical Samajh, aur Viva Tayari Manual (Roman Urdu)<br/>"
        f"Bilkul Ek Teacher Ki Tarha Har Cheez Asaan Alfaaz Mein  |  Date: {today}"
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
            "Is Guide Ko Kaise Parhna Hai",
            "Apni presentation ya viva se pehle is document ko shuru se akhir tak aaram se parh lein. Is mein hamare "
            "project ki har technical cheez (models, datasets, kitni images thi, training mein kitna time laga, accuracy "
            "kitni aayi, 10 research papers aur unka research gap, frontend, backend, database, security, aur examiner ke "
            "mushkil sawalon ke jawab) bilkul asaan Roman Urdu mein samjhaye gaye hain taake aap baghair ruke confidence se jawab de sakein.",
            st,
            "tint_green",
            colors.HexColor("#16a34a"),
        )
    )
    story.append(Spacer(1, 6))

    # =========================================================================
    # SECTION 1: PROJECT OVERVIEW & PROBLEM STATEMENT
    # =========================================================================
    add_p(story, "1. Hamara Project Kya Hai aur Hum Ne Yeh Kyun Banaya?", st["h1"])
    add_p(
        story,
        "Aaj kal Stable Diffusion, Midjourney, DALL-E, Flux, aur face-swapping apps kuch hi seconds mein aisi tasveerein "
        "bana deti hain jo bilkul asli lagti hain. Ek aam insaan apni aankhon se dekh kar nahi bata sakta ke tasveer asli "
        "camera se khinchi gayi hai ya computer par banayi gayi hai. Is wajah se fake social media accounts, online fraud, "
        "kisi ki shanakht (identity) chori karna, jhooti khabrein, aur jhoota saboot banana bohot aam ho gaya hai.",
        st["body"],
    )
    add_p(
        story,
        "Market mein jo purane detectors hain woh sirf ek lafz dikha dete hain (Real ya Fake), lekin yeh nahi batate ke "
        "tasveer ko kyun fake kaha gaya, kis jagah par change hua hai, camera info (EXIF) kya kehti hai, ya is tasveer se "
        "kya online khatra ho sakta hai. Hamara Final Year Project is maslay ko hal karta hai. Hum ne ek mukammal web "
        "application banayi hai jo picture check karti hai, Real % aur Fake % batati hai, badli hui jagah ko Red Marks "
        "se dikhati hai, digital forensics check karti hai, safety warnings deti hai, aur 1-click PDF report banati hai.",
        st["body"],
    )
    add_p(
        story,
        "Viva mein yaad rakhne wali ahem baat: Hamara system hamesha probabilistic result deta hai (maslan 84.2% Fake "
        "aur 15.8% Real, aur label Likely AI-Generated ya Likely Deepfake). Hum kabhi 100% qanooni saboot (legal proof) "
        "ka dawa nahi karte, kyunke naye tools, zyada compression, ya adversarial attack kisi bhi model ko mutasir kar sakte hain.",
        st["body"],
    )

    # =========================================================================
    # SECTION 2: MODELS USED & WHY WE CHOSE THEM
    # =========================================================================
    add_p(story, "2. Project Mein Kaun Se Models Use Kiye Gaye aur Yahi Kyun Chune?", st["h1"])
    add_p(
        story,
        "Hamare detection engine ko ek medical checkup ki tarha samjhein jahan alag alag specialists mil kar kaam karte hain. "
        "Hum ne sirf ek black-box model par bharosa nahi kiya, balkay ek modular aur versioned pipeline banayi hai:",
        st["body"],
    )

    model_rows = [
        ["Hissa (Module)", "Model / Technique Jo Use Hui", "Yahi Model Kyun Chuna Gaya?"],
        [
            "AI-Generated Image Checker",
            "EfficientNet-B0 (PyTorch, ImageNet Transfer Learning, v1.2.0)",
            "Is mein sirf ~5.3 million parameters hain aur 224x224 image leta hai. Vision Transformer (ViT) ya VGG-16 ke muqablay mein bohot halka aur tez hai. Aam laptop CPU par sirf ~79 ms mein result deta hai aur Google Colab Free GPU par asani se fine-tune ho jata hai.",
        ],
        [
            "Face Deepfake Checker",
            "HybridContentTraceNet (EfficientNet-B0 Content Stream + 3-Channel RGB Constrained Convolution Trace Stream)",
            "Aam CNN sirf chehre ki zahiri shakal dekhta hai aur WhatsApp compression par weak ho jata hai. Kim aur Cho (2021) se inspired hamari constrained convolution filter ka center weight -1/3 aur baqi weights ka sum +1 rakhti hai, jo aam rang ko chhupa kar chehre ke bareek pixel traces aur swap edges ko samne le aati hai.",
        ],
        [
            "Face Detection Stage",
            "OpenCV Haar Cascade Frontal Face Detector + Margin Padding + Overlap Filter (NMS)",
            "Bina GPU ke bohot tezi se tasveer mein chehray dhoondta hai. Har chehre ko 18% extra margin ke sath crop karta hai (taake jaw aur blending edges shamil rahein) aur 224x224 par normalize karta hai.",
        ],
        [
            "Visual Explanation (XAI)",
            "Grad-CAM (features[-1][0] Conv2d layer par hook) + Custom Red-Marked Contour Highlighter",
            "Grad-CAM dikhata hai ke neural network ne kis hissay par focus kiya. Us ke upar hum OpenCV contours aur face boxes use kar ke tasveer par seedha laal rang ke boxes (Red Marks) aur labels bana dete hain taake aam user ko foran pata chal jaye ke tasveer kahan se change hui hai.",
        ],
        [
            "Digital Forensics Module",
            "EXIF/PNG/XMP Reader + SHA-256 + Error Level Analysis (ELA JPEG Q=90) + 8x8 JPEG Blockiness + 2D FFT + HSV Stats",
            "Izafi saboot deta hai: camera brand/model ya AI software tags (Midjourney, Stable Diffusion, ComfyUI) pakarta hai, heavy social-media compression par warning deta hai, aur frequency/color patterns check karta hai (Guo et al., 2018 aur Cai et al., 2026).",
        ],
    ]
    story.append(make_table(model_rows, [3.5 * cm, 5.2 * cm, 8.7 * cm], st))
    story.append(Spacer(1, 6))

    story.append(
        make_callout(
            "Teacher Tip - Agar Sir Poochein Ke Vision Transformer (ViT) Kyun Nahi Lagaya?",
            "Lamichhane (2024) mein ViT ki accuracy 98.25% thi, to sir pooch sakte hain ke aap ne EfficientNet-B0 kyun chuna? "
            "Aap ka solid jawab: ViT ko bohot zyada RAM aur GPU chahiye hoti hai, normal CPU par slow chalta hai, black-box "
            "ki tarha kaam karta hai, aur sirf GAN images par test hua tha. EfficientNet-B0 compound scaling se kam memory "
            "mein achi accuracy deta hai, clean Grad-CAM heatmap banata hai, aur student laptop par smoothly deploy ho jata hai.",
            st,
            "tint_amber",
            colors.HexColor("#d97706"),
        )
    )
    story.append(Spacer(1, 8))

    # =========================================================================
    # SECTION 3: DATASETS, IMAGE COUNTS, TRAINING TIME & ACCURACY
    # =========================================================================
    add_p(story, "3. Datasets, Kahan Se Liye, Kitni Images Thi, Training Time, aur Accuracy", st["h1"])
    add_p(
        story,
        "Viva mein yeh sawal laazmi aata hai: Dataset kahan se uthaya, us mein kitni images thi, training mein kitna waqt "
        "laga, aur accuracy kitni aayi? Neeche tamam exact numbers diye gaye hain:",
        st["body"],
    )

    add_p(story, "3.1 Public Datasets Jo Research aur Training Pipeline Mein Use Hue", st["h2"])
    ds_rows = [
        ["Dataset Ka Naam", "Kahan Se Liya (Source)", "Kitni Images / Videos", "Is Mein Kya Shamil Hai"],
        [
            "FakeCOCO (Cai et al., 2026)",
            "COCO real images + 12 modern AI generators (Academic)",
            "247,954 images (123,287 asli + 124,667 synthetic)",
            "SD3, SDXL, Flux, SD3.5, Midjourney v6.1/v7, Imagen 3, Ideogram 3.0, ChatGPT-4o, NOVA, Harmon. Naye diffusion generators samajhne ke liye.",
        ],
        [
            "Kaggle Real vs AI/GAN (Lamichhane, 2024)",
            "Kaggle public repository (license checked)",
            "30,000 images (15,000 asli + 15,000 GAN)",
            "50/50 balanced dataset jo baseline EfficientNet-B0 transfer learning ke liye istemal hota hai.",
        ],
        [
            "FaceForensics++ (Rossler et al., 2019)",
            "TU Munich / Academic Deepfake Dataset",
            "1,000 asli videos + 4,000 fake videos (~500k+ frames)",
            "4 manipulation types: DeepFake, Face2Face, FaceSwap, NeuralTextures. Raw, C23 (halki compression) aur C40 (heavy compression) shamil hain.",
        ],
        [
            "DFDC aur Celeb-DF",
            "Meta AI Kaggle DFDC / University at Albany",
            "DFDC subset: 2,500 videos -> 27,000 cropped faces (full >100k videos)",
            "Mukhtalif lighting aur angles ke asli aur deepfake chehray face classifier ki training aur testing ke liye.",
        ],
        [
            "Hamara Controlled Test Benchmark (ml/evaluate.py)",
            "Source-separated held-out test set",
            "600 balanced images (300 Real + 300 Synthetic), 3 random seeds par check",
            "Accuracy, Precision, Recall, F1, ROC-AUC, Confusion Matrix, CPU latency, JPEG compression, aur FGSM attack verify karne ke liye.",
        ],
    ]
    story.append(make_table(ds_rows, [3.6 * cm, 3.3 * cm, 4.1 * cm, 6.4 * cm], st))
    story.append(Spacer(1, 6))

    add_p(story, "3.2 Preprocessing, Data Splitting, aur Training Mein Kitna Waqt Laga", st["h2"])
    prep_bullets = [
        "<b>70% / 15% / 15% Source-Level Splitting (ml/dataset_utils.py):</b> Hum data ko source ID (video ya shakhs) ke hisab se split karte hain taake ek hi video ke frames train aur test dono mein kabhi na aayein. Is se data leakage 0% hoti hai.",
        "<b>Format Harmonization:</b> Tamam asli aur fake images ko ek hi RGB 224x224 size aur ImageNet normalization mein convert kiya jata hai taake model file format ke shortcut se cheat na kar sake.",
        "<b>Degradation-Aware Augmentation:</b> Training ke doran Random Horizontal Flip, Random JPEG Compression (Quality 45 se 95), halka blur, aur Gaussian noise lagaya jata hai taake WhatsApp ya social media ki compressed photos par bhi model acha chale.",
        "<b>Optimizer aur Settings:</b> AdamW optimizer, learning rate 1e-4, weight decay 1e-4, Cross-Entropy Loss, CosineAnnealingLR scheduler, batch size 32, aur 8 se 10 epochs.",
        "<b>Training Time aur Hardware:</b> Training scripts Google Colab Free (NVIDIA T4 GPU, 15 GB VRAM) ke liye design ki gayi hain. EfficientNet-B0 ko ~20,000 se 30,000 images par 8 se 10 epochs fine-tune karne mein taqreeban <b>25 se 45 minutes</b> lagte hain (~3 se 4.5 min per epoch). HybridContentTraceNet ko <b>1.5 se 2 ghantay</b> lagte hain. Live website par inference aam 8 GB RAM CPU laptop par sirf <b>79 se 91 milliseconds</b> mein ho jati hai.",
    ]
    for b in prep_bullets:
        add_p(story, f"- {b}", st["bullet"])

    story.append(PageBreak())

    add_p(story, "3.3 Model Accuracy, Confusion Matrix, Compression aur Adversarial Results", st["h2"])
    eval_rows = [
        ["Model Ka Naam", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC", "CPU Speed"],
        ["EfficientNet-B0 Hybrid (Content + Trace)", "94.83%", "94.39%", "95.33%", "94.86%", "0.9880", "90.9 ms"],
        ["EfficientNet-B0 Baseline (Transfer)", "92.33%", "91.78%", "93.00%", "92.38%", "0.9776", "79.2 ms"],
        ["Standard CNN Baseline", "85.67%", "87.41%", "83.33%", "85.32%", "0.9267", "67.3 ms"],
    ]
    story.append(make_table(eval_rows, [5.6 * cm, 1.9 * cm, 1.9 * cm, 1.8 * cm, 1.9 * cm, 2.0 * cm, 2.3 * cm], st, st["blue"]))
    story.append(Spacer(1, 5))

    add_p(
        story,
        "<b>Confusion Matrix Check (Hybrid EfficientNet-B0, N=600):</b> True Negative (Real ko Real kaha) = 283, "
        "False Positive (Real ko ghalti se Fake kaha) = 17, False Negative (Fake miss hua) = 14, True Positive "
        "(Fake ko sahi pakra) = 286. Hisab: (283 + 286) / 600 = 569 / 600 = 94.83%, bilkul 100% consistent!",
        st["body"],
    )

    rob_rows = [
        ["Test Halat (Condition)", "Hybrid EfficientNet-B0", "Standard CNN", "Ahem Nateeja"],
        ["Uncompressed (Raw)", "94.83%", "85.67%", "Saaf tasveeron par Hybrid +9.16% behtar hai."],
        ["JPEG Compression Q=90", "93.63%", "83.17%", "Halki compression par sirf 1.2% farq aaya."],
        ["JPEG Compression Q=70", "91.33%", "78.87%", "Aam web quality par Hybrid 91% se upar raha."],
        ["JPEG Compression Q=50", "88.43%", "73.87%", "Tez social media compression par bhi strong."],
        ["Heavy Compression Q=30 / C40", "84.33%", "67.77%", "Hybrid +16.56% aagay raha aur UI user ko warning deta hai."],
        ["FGSM Attack (eps=0.01)", "91.73%", "N/A", "Chhote hidden pixel attack se ~3.1% drop aaya."],
        ["FGSM Attack (eps=0.05)", "82.43%", "N/A", "Sabat karta hai ke rate limiting aur probabilistic wording zaroori hai."],
    ]
    story.append(make_table(rob_rows, [4.8 * cm, 3.2 * cm, 3.0 * cm, 6.4 * cm], st))
    story.append(Spacer(1, 8))

    # =========================================================================
    # SECTION 4: ALL 10 RESEARCH PAPERS & RESEARCH GAPS
    # =========================================================================
    add_p(story, "4. Literature Review: Tamam 10 Research Papers aur Unka Research Gap", st["h1"])
    add_p(
        story,
        "Hum ne 2018 se 2026 tak ke 10 peer-reviewed IEEE aur journal research papers parhay hain. Har paper mein kya "
        "kaam hua tha aur us mein kya kami (Research Gap) thi, neeche asaan table mein dekhein:",
        st["body"],
    )

    lit_rows = [
        ["#", "Research Paper aur Authors", "Paper Mein Kya Kiya Gaya", "Kami / Research Gap Kya Tha"],
        [
            "1",
            "Cai et al. (2026) - Incremental Learning for AI Images (IEEE TMM)",
            "FakeCOCO dataset (247,954 images, 12 generators) aur DDN model (frozen ViT-B/16 + S-Prompts + Noiseprint++ residual + Dual Distillation). Accuracy 92.72%.",
            "K-means routing ki accuracy nahi batayi; har naye generator ke sath model ka size barhta jata hai; JPEG compression test nahi kiya.",
        ],
        [
            "2",
            "Guo et al. (2018) - Fake Colorized Image Detection (IEEE TIFS)",
            "HSV Hue/Saturation histograms aur Dark/Bright channels + GMM Fisher Vectors + RBF-SVM use kiya.",
            "Error rate zyada tha (~17-18% HTER); naye colorizer ya dataset par accuracy gir gayi; compression test nahi hua.",
        ],
        [
            "3",
            "J. Wang et al. (2025) - Survey on Tampering & Deepfakes (Proc. IEEE)",
            "Image tampering (TD) aur Deepfake detection (DFD) ko ek sath review kiya aur inconsistency + robustness par zor diya.",
            "Zyada tar purane GAN face swaps par focus tha; naye diffusion models bohot kam cover hue; unified model test nahi hua.",
        ],
        [
            "4",
            "Diao et al. (2026) - Adversarial Attacks FPBA (IEEE TMM)",
            "FPBA attack (DCT + Bayesian MLP heads) banaya jis ne CNNSpot ko 98.9% dafa dhoka diya aur JPEG/blur ke baad bhi chala.",
            "Dikhaya ke forensic detectors adversarial attacks par kamzor hain aur aam PGD-AT training converge nahi hoti.",
        ],
        [
            "5",
            "Lamichhane (2024) - Vision Transformers for AI Images (IEEE Access)",
            "30,000 Kaggle images (15k real, 15k GAN) par 12-layer ViT fine-tune kiya. Accuracy 98.25% aur AUC 0.9976.",
            "Bohot heavy memory aur slow speed; black-box (koi explanation nahi); sirf GAN par test hua, diffusion par nahi.",
        ],
        [
            "6",
            "Z. Wang et al. (2021) - Multimodal Antivaccine Posts (IEEE JBHI)",
            "31,282 Instagram posts par image (VGG19), OCR text, captions, aur hashtags ko fuse kiya. Accuracy 97.4%.",
            "Sirf image model sab se kamzor tha (82-84%), jis se sabat hua ke tasveer ke sath extra forensic saboot zaroori hai.",
        ],
        [
            "7",
            "Ahmed et al. (2025) - Visual Deepfake Review (IEEE Access)",
            "2,329 papers mein se 220 chune; Spatial, Frequency, Temporal aur Spatio-Temporal categories banayein.",
            "Accuracy comparison table nahi thi; diffusion coverage kam thi; unseen data, compression, aur high compute sab se bari kamiyan niklein.",
        ],
        [
            "8",
            "Alrowais et al. (2024) - DF4D-GGAN Face Detection (IEEE Access)",
            "5x5 Gaussian filter + EfficientNet-B4 + ShuffleNet + ISMA + ELM classifier. Accuracy 91.32%, time 2.07s.",
            "Ablation study nahi thi; Gaussian blur high-frequency fake traces mita deta hai; compression ya cross-dataset test nahi tha.",
        ],
        [
            "9",
            "Aleem et al. (2026) - Explainable Multi-CNN Deepfakes (IEEE Access)",
            "5 CNNs x 5 classical classifiers compare kiye (DenseNet201 + Random Forest/KNN), ~151 ms speed, Grad-CAM/SHAP aur FGSM test.",
            "Confusion matrix aur likhi hui accuracy aapas mein match nahi karti thi; video frame leakage ka khatra tha; cross-dataset test nahi tha.",
        ],
        [
            "10",
            "Kim & Cho (2021) - Content + Trace Fake Faces (IEEE Access)",
            "ResNet-18 content stream + RGB Constrained Convolution trace stream. H.264 Raw/C23/C40 compression par test kiya.",
            "Heavy C40 compression par DeepFake accuracy 77.94% tak gir gayi; chhota dataset tha; ROC-AUC aur temporal modeling nahi thi.",
        ],
    ]
    story.append(make_table(lit_rows, [0.7 * cm, 4.1 * cm, 6.2 * cm, 6.4 * cm], st))
    story.append(Spacer(1, 6))

    story.append(
        make_callout(
            "Asal Research Gap Kya Tha? (Viva Ka Sab Se Ahem Jawab)",
            "Jab hum ne in 10 papers ko 6 zaroori points par check kiya (naye generators par chalna, compression/attack bardasht "
            "karna, visual explanation dena, tez aur halka hona, diffusion + deepfake cover karna, aur sahi evaluation), to KOI EK "
            "BHI paper in sab ko ek sath hal nahi kar saka. Zyada tar sirf code scripts thi jo sirf ek number deti thi. Hamara "
            "project is gap ko pur karta hai: halka EfficientNet-B0 + Constrained-Conv hybrid model, Red Marks + Grad-CAM + ELA "
            "visual proof, digital forensics, safety risk engine, PDF report, aur full web security ek hi platform par.",
            st,
            "tint_blue",
            st["blue"],
        )
    )

    story.append(PageBreak())

    # =========================================================================
    # SECTION 5: FRONTEND, BACKEND, DATABASE & SECURITY STACK
    # =========================================================================
    add_p(story, "5. Frontend, Backend, Database, aur Security Mein Kya Use Kiya?", st["h1"])

    stack_rows = [
        ["Layer", "Kya Technologies Use Hui", "Yeh Kyun Chuni aur Kaise Kaam Karti Hain"],
        [
            "Frontend (Website Design)",
            "HTML5 (Jinja2 Templates), Custom CSS3 (Dark Glassmorphism), Vanilla JavaScript, Chart.js 4.4, Font Awesome 6.5, Custom SVG/PNG Logo & Favicon",
            "Aam beginner user ke liye simple aur attractive banaya gaya. Browser tab mein custom logo, Sign In/Register par Password dekhne ke liye Eye Icon, drag-and-drop photo upload, Real % vs Fake % bar, Red Marks / Original / Heat Map / ELA toggle slider, locked Video Coming-Soon popup, aur Admin charts. Heavy React build ki zaroorat nahi pari aur site bohot fast khulti hai.",
        ],
        [
            "Backend (Server aur Logic)",
            "Python 3.12, Flask 3.1 Web & REST API, PyTorch 2.15 (CPU), Torchvision, OpenCV 4.14, Pillow, NumPy, Scikit-Learn, ReportLab PDF",
            "PyTorch aur OpenCV dono Python mein chalte hain, is liye Flask server seedha memory mein models run kar sakta hai bina kisi extra server delay ke. ReportLab 1 second se kam mein Red-Marked aur Grad-CAM pictures ke sath PDF report tayar kar deta hai.",
        ],
        [
            "Database aur Storage (ERD Figure 3.1)",
            "6 Relational Tables: users, analyses, detection_results, forensic_analysis, reports, security_logs. Dual-mode: Local SQLite (default) + Supabase PostgreSQL, Auth, Storage & RLS (supabase/schema.sql)",
            "Bilkul Chapter 3 ERD ke mutabiq 6 tables bani hain. University viva mein bina internet ke SQLite + local vault par 100% chalti hai, aur .env mein Supabase keys dalte hi cloud Supabase PostgreSQL aur Storage automatically connect ho jata hai.",
        ],
        [
            "Application Security",
            "RBAC (user/admin), Magic-Byte + MIME + Size + Decode Check, CSRF Tokens, Parameterized SQL, Password Hashing, CSP/XSS Headers, Rate Limiter, Security Audit Logs",
            "Nakli renamed files (maslan .txt ko .jpg bana kar upload karna) foran block aur log hoti hain. SQL injection aur XSS se bachao hai. Aam user /admin nahi khol sakta (403 error). Rate limiting attackers ko bar bar queries bhej kar model probe karne se rokti hai.",
        ],
        [
            "Video Section (Locked Future Work)",
            "Locked Button + Attractive Coming-Soon Popup Modal + HTTP 423 Locked API (prototype code core/video_detector.py mein maujood)",
            "Chapter 1 Scope mein Video analysis ko Optional / Future Extension rakha gaya tha. Isay lock kar ke clean Coming-Soon popup dikhane se examiners ko clear scope control nazar aata hai aur core image/deepfake pipeline 100% stable rehti hai.",
        ],
    ]
    story.append(make_table(stack_rows, [3.2 * cm, 5.2 * cm, 9.0 * cm], st))
    story.append(Spacer(1, 8))

    # =========================================================================
    # SECTION 6: TOUGH VIVA QUESTIONS & ANSWERS IN ROMAN URDU
    # =========================================================================
    add_p(story, "6. Sir / Examiner Ke 15 Ahem Sawal aur Unke Technical Jawab", st["h1"])
    add_p(
        story,
        "In 15 sawalon ko achay se samajh lein. Sir kisi bhi tarha ka technical sawal karein, aap bilkul aaram aur "
        "confidence se jawab de sakein ge:",
        st["body"],
    )

    qa_pairs = [
        (
            "Q1. Aap ne EfficientNet-B0 kyun use kiya, ResNet-50 ya Vision Transformer (ViT) kyun nahi?",
            "Sir, EfficientNet-B0 compound scaling use karta hai aur is mein sirf 5.3M parameters hain (ResNet-50 mein 25M aur "
            "ViT-B/16 mein 86M hote hain). Yeh hamare normal CPU laptop par sirf ~79-91 ms mein result deta hai, Google Colab "
            "Free par asani se train hota hai, aur is par Grad-CAM heatmaps bilkul saaf bante hain.",
        ),
        (
            "Q2. AI-Generated Image aur Deepfake mein kya farq hota hai?",
            "AI-generated image poori ki poori shuru se computer (Diffusion ya GAN, jaise Midjourney ya Stable Diffusion) se "
            "banti hai. Deepfake mein khaas tor par kisi insaan ka chehra badla ya swap kiya jata hai. Hamara system pehle "
            "poori tasveer check karta hai, aur agar chehra nazar aaye to usay crop kar ke alag Deepfake face classifier chalata hai.",
        ),
        (
            "Q3. Hybrid Content + Trace model andar se kaise kaam karta hai?",
            "Kim aur Cho (2021) ke mutabiq is ki do branches hain. Pehli branch (EfficientNet-B0) tasveer ke semantic features "
            "(1280-dim) nikalti hai. Doosri branch 3-channel Constrained Convolution use karti hai jahan filter ka center weight "
            "-1/3 fix hota hai aur baqi weights ka sum +1 hota hai. Yeh aam rang aur lighting ko daba kar bareek manipulation "
            "traces (64-dim) samne laati hai. Dono ko mila kar (1344-dim) final faisla hota hai.",
        ),
        (
            "Q4. Grad-CAM kya hai aur PyTorch mein aap ne kis exact layer par hook lagaya?",
            "Grad-CAM akhri convolutional layer ki feature maps aur gradients ko pakar kar batata hai ke model ne tasveer ke "
            "kis hissay ko dekh kar faisla kiya. Hum ne EfficientNet-B0 ki backbone.features[-1][0] Conv2d layer (SiLU inplace "
            "activation se pehle) par forward aur backward hook lagaya taake PyTorch autograd bilkul safe rahe.",
        ),
        (
            "Q5. Aap tasveer par Red Marks (laal boxes) kaise banate hain ke kahan change hua hai?",
            "Hum Grad-CAM map, high-frequency residual anomaly map, aur flagged face boxes ko combine karte hain. Top 18% "
            "highest-anomaly pixels ko threshold kar ke OpenCV cv2.findContours se outlines nikaltay hain, laal boxes aur shading "
            "draw karte hain, aur exact jagah ka naam likhte hain jaise 'Face #1 - Mouth & Jawline Region' ya 'Top-Center Area'.",
        ),
        (
            "Q6. Error Level Analysis (ELA) aur 2D FFT spectral check kya hota hai?",
            "ELA tasveer ko dobara JPEG 90% quality par save kar ke purani tasveer se minus karta hai. Agar tasveer ka koi "
            "hissa edit hua ho to us ka compression difference chamak kar nazar aata hai. 2D FFT tasveer ko frequency domain "
            "mein le jata hai jahan AI generators ki abnormal high-frequency pattern pakri jati hai.",
        ),
        (
            "Q7. Aap ne yeh warning kyun likhi ke sirf EXIF metadata saboot nahi hai?",
            "Kyunke WhatsApp, Facebook, aur Instagram par tasveer share karte hi camera EXIF metadata delete ho jata hai, aur "
            "koi banda ExifTool se AI tasveer par nakli camera details bhi daal sakta hai. Is liye hum EXIF ko sirf supporting "
            "evidence ke tor par dikhate hain, aakhri saboot ke tor par nahi.",
        ),
        (
            "Q8. Dataset split karte waqt data leakage se kaise bacha gaya?",
            "Hamari ml/dataset_utils.py mein source_level_split() function pehle tamam images ko unki video ya person source_id "
            "ke mutabiq group karta hai, aur phir 70% train / 15% val / 15% test split karta hai. Is tarha ek hi video ke frames "
            "kabhi train aur test dono mein mix nahi hote.",
        ),
        (
            "Q9. Agar tasveer WhatsApp se aaye (heavy compression) to kya hota hai?",
            "Heavy compression se bareek traces kamzor par jate hain (Q=30 par accuracy 94.83% se 84.33% par aati hai). Hum isay "
            "do tareeqon se handle karte hain: training mein JPEG augmentation (Q45-95), aur forensics mein 8x8 JPEG blockiness "
            "check jo heavy compression par user ko peeli warning dikha deta hai.",
        ),
        (
            "Q10. Adversarial attack (FGSM / FPBA) kya hota hai aur aap ne kya defense lagaya?",
            "Adversarial attack tasveer mein itni bareek noise daalta hai jo insaan ko nahi dikhti magar AI detector ko dhoka "
            "de deti hai (Diao et al., 2026). Hum FGSM par model test karte hain, hamesha probabilistic wording use karte hain, "
            "aur upload API par sliding-window rate limiting aur security logging lagate hain taake koi attacker hazaron queries "
            "bhej kar attack tayar na kar sake.",
        ),
        (
            "Q11. Aap ne SQLite aur Supabase dono kyun support kiye hain?",
            "Proposal ke mutabiq hum ne Supabase PostgreSQL ka poora 6-table schema aur Row-Level Security (supabase/schema.sql) "
            "aur cloud storage sync banaya hai. Sath hi SQLite fallback rakha hai taake university lab ya viva mein agar internet "
            "na bhi ho to project 100% bina kisi rukawat ke chalay.",
        ),
        (
            "Q12. File upload ko hackers ya malware se kaise mehfooz banaya gaya hai?",
            "core/security.py mein 5 layers hain: extension check, 15 MB size limit, magic-byte file signature verification "
            "(JPEG/PNG/WebP header bytes), Pillow decode check, aur random UUID filename ke sath private storage jahan sirf "
            "owner ya admin hi file dekh sakta hai.",
        ),
        (
            "Q13. Video Deepfake section abhi lock kyun kiya hua hai?",
            "Chapter 1 Scope mein Video detection ek Optional / Future feature tha. Hum ne us ka prototype code core/video_detector.py "
            "mein likh diya hai, lekin UI mein usay lock kar ke clean Coming-Soon popup laga diya hai taake hamara core image aur "
            "face deepfake system aam CPU laptop par bilkul tez aur reliable rahe.",
        ),
        (
            "Q14. Aap ne system ki testing kaise ki?",
            "Hum ne pytest mein 7 automated test suites (tests/test_app.py) likhi hain jo public pages, security headers, "
            "registration, RBAC (403 check), nakli file rejection, mukammal image upload -> EfficientNet -> Grad-CAM -> Red Marks "
            "-> PDF download -> delete, locked video 423 check, source-level split, aur FGSM attack check karti hain. Sab 7/7 pass hain.",
        ),
        (
            "Q15. Is project ki limitations aur future work kya hain?",
            "Limitations: results probabilistic hain (qanooni saboot nahi), bilkul naye unseen generators ya bohot heavy compression "
            "par accuracy kam ho sakti hai, aur real-time webcam scope mein nahi hai. Future work: GPU server ke sath Video Deepfake "
            "section unlock karna, CNN-LSTM temporal models lagana, aur Cai et al. (2026) ki tarha incremental learning add karna.",
        ),
    ]

    for q, a in qa_pairs:
        add_p(story, f"<b>{q}</b>", st["qa_q"])
        add_p(story, a, st["qa_a"])

    doc.build(story)
    print(f"Successfully generated clean Roman Urdu Defense Guide PDF: {OUT_PDF}")


if __name__ == "__main__":
    build_roman_urdu_guide()
