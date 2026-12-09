"""
Cybersecurity Risk Analysis Engine (Table 1.1 Row 5 & Chapter 1 Objective 7):
Maps AI-generated / Deepfake detection results and forensic findings to structured
potential cybersecurity risks (Identity Impersonation, Fraud, Social Engineering,
Manipulated Media / Disinformation, Biometric Spoofing) as an analytical aid,
without claiming that a crime has occurred.
"""

from __future__ import annotations

from typing import Any

PROBABILISTIC_DISCLAIMER = (
    "Analytical Aid Disclaimer: Detection outputs and risk assessments are probabilistic "
    "analytical indicators produced by an academic prototype. They do not constitute legal proof "
    "and do not claim that fraud, impersonation, or any criminal offence has occurred."
)


def assess_cybersecurity_risk(
    media_type: str,
    detection_results: list[dict[str, Any]],
    forensics: dict[str, Any],
    faces_detected: int = 0,
) -> dict[str, Any]:
    """Compute structured cybersecurity risk profile, categories, and mitigations."""
    max_synthetic_prob = 0.0
    ai_prob = 0.0
    deepfake_prob = 0.0
    flagged = False

    for res in detection_results:
        dtype = res.get("detection_type", "")
        conf = float(res.get("confidence", 0.0))
        label = res.get("label", "")
        is_fake = label.startswith("Likely AI") or label.startswith("Likely Deepfake")
        # Convert confidence to probability of synthetic/manipulated
        fake_prob = conf if is_fake else (1.0 - conf)
        if dtype == "ai_generated":
            ai_prob = fake_prob
        elif dtype in ("deepfake", "video_deepfake"):
            deepfake_prob = max(deepfake_prob, fake_prob)
        if is_fake:
            flagged = True
        max_synthetic_prob = max(max_synthetic_prob, fake_prob)

    comp = forensics.get("compression_indicators", {}) or {}
    exif = forensics.get("exif_metadata", {}) or {}
    heavy_comp = bool(comp.get("heavy_compression_warning", False))
    ai_meta_sig = bool(exif.get("ai_signature_found", False))

    # Weighted analytical risk score (0-100)
    raw_score = max_synthetic_prob * 85.0
    if faces_detected > 0 and deepfake_prob >= 0.55:
        raw_score += 10.0
    if media_type == "video" and deepfake_prob >= 0.55:
        raw_score += 5.0
    if ai_meta_sig:
        raw_score += 5.0
    risk_score = int(round(max(5.0, min(98.0, raw_score))))

    if risk_score >= 75:
        risk_level = "High"
        badge_color = "danger"
    elif risk_score >= 55:
        risk_level = "Elevated"
        badge_color = "warning"
    elif risk_score >= 35:
        risk_level = "Moderate"
        badge_color = "info"
    else:
        risk_level = "Low"
        badge_color = "success"

    # Build structured risk categories
    categories = []

    # 1. Identity Impersonation
    imp_score = int(round(min(98, (deepfake_prob * 90 + (10 if faces_detected > 0 else 0)))))
    if faces_detected > 0 or media_type == "video":
        categories.append(
            {
                "name": "Identity Impersonation",
                "severity": _severity_from_score(imp_score),
                "score": imp_score,
                "description": (
                    "Facial media with manipulation indicators could potentially be used to impersonate "
                    "an individual across social profiles, video calls, or messaging platforms."
                    if imp_score >= 50
                    else "Low facial manipulation signal; standard identity verification hygiene still applies."
                ),
            }
        )

    # 2. Financial & Social Engineering Fraud
    fraud_score = int(round(min(96, max_synthetic_prob * 88 + (6 if faces_detected > 0 else 0))))
    categories.append(
        {
            "name": "Social Engineering & Fraud",
            "severity": _severity_from_score(fraud_score),
            "score": fraud_score,
            "description": (
                "Synthetic visuals are frequently leveraged in phishing, romance scams, executive fraud, "
                "or fabricated urgency requests to bypass human skepticism."
                if fraud_score >= 50
                else "Minimal synthetic indicators; verify sender context independently for sensitive requests."
            ),
        }
    )

    # 3. Manipulated Media & Disinformation
    disinfo_score = int(round(min(97, max(ai_prob, deepfake_prob) * 92)))
    categories.append(
        {
            "name": "Disinformation & Manipulated Media",
            "severity": _severity_from_score(disinfo_score),
            "score": disinfo_score,
            "description": (
                "High probability of synthetic or altered visual content poses a risk of misleading "
                "audiences if circulated as authentic journalism, social media news, or public statements."
                if disinfo_score >= 50
                else "No strong synthetic generation artifacts flagged; cross-check original source provenance."
            ),
        }
    )

    # 4. Biometric / KYC Spoofing (if face detected)
    if faces_detected > 0:
        kyc_score = int(round(min(95, deepfake_prob * 85 + (8 if media_type == "video" else 2))))
        categories.append(
            {
                "name": "Biometric / KYC Verification Spoofing",
                "severity": _severity_from_score(kyc_score),
                "score": kyc_score,
                "description": (
                    "Potentially manipulated facial imagery may be used to attempt spoofing of remote "
                    "identity onboarding (e-KYC) or liveness checks."
                    if kyc_score >= 50
                    else "Low spoofing risk detected in visual stream."
                ),
            }
        )

    # 5. Evidence Integrity & Provenance Uncertainty
    prov_score = 45 if not exif.get("has_exif") else 20
    if heavy_comp:
        prov_score += 20
    if flagged:
        prov_score = max(prov_score, int(round(max_synthetic_prob * 82)))
    prov_score = min(95, prov_score)
    categories.append(
        {
            "name": "Digital Evidence Integrity",
            "severity": _severity_from_score(prov_score),
            "score": prov_score,
            "description": (
                "Missing original camera metadata, re-encoding artifacts, or AI indicators reduce "
                "chain-of-custody reliability for investigative or evidentiary review."
            ),
        }
    )

    # Actionable recommendations
    recommendations = []
    if flagged:
        recommendations.extend(
            [
                "Do not rely on this media alone for identity verification, financial approvals, or public reporting.",
                "Verify provenance via an independent out-of-band channel (e.g., direct callback or original camera file).",
                "Inspect the Grad-CAM activation heatmap and ELA forensic map for localized anomalies.",
                "Preserve the original file and SHA-256 hash along with the exported PDF forensic report.",
            ]
        )
    else:
        recommendations.extend(
            [
                "No strong synthetic indicators were detected; however, automated detectors can be bypassed by unseen generators or adversarial perturbations.",
                "Confirm source credibility and context before acting on sensitive media.",
            ]
        )
    if heavy_comp:
        recommendations.append(
            "Heavy compression was detected — request an uncompressed original copy if high-assurance review is needed."
        )

    return {
        "risk_level": risk_level,
        "risk_score": risk_score,
        "badge_color": badge_color,
        "categories": categories,
        "recommendations": recommendations,
        "disclaimer": PROBABILISTIC_DISCLAIMER,
    }


def _severity_from_score(score: int) -> str:
    if score >= 75:
        return "High"
    if score >= 55:
        return "Elevated"
    if score >= 35:
        return "Moderate"
    return "Low"
