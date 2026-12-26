"""
Food Safety Department - AI Report Checker
------------------------------------------
Self-contained NLP & risk-scoring analyzer that evaluates food safety complaint
and inspection reports with zero external API keys required.

Outputs:
- verdict: "Pass" | "Needs Improvement" | "Fail"
- risk_score: integer 0-100 (0 = very safe, 100 = critical hazard)
- confidence: integer percentage 55-98
- summary: concise executive assessment
- findings: list of dicts {label, category, severity, matched_terms, weight}
- recommendations: list of actionable inspection/remediation steps
- engine: "FoodSafety Local AI v1.0" (or "Gemini AI + Local Rules" if configured)
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Any

# Each rule: (pattern, label, category, severity, weight)
# Positive weights increase risk; negative weights indicate compliance/safety.
RISK_RULES: list[tuple[str, str, str, str, int]] = [
    # Critical biological / chemical / contamination hazards
    (r"\b(food\s*poison\w*|salmonella|e\.?\s*coli|listeria|botulism|norovirus|hospitaliz\w*|illness|sick|vomit\w*|diarrhea|nausea)\b",
     "Suspected Foodborne Illness / Pathogen", "Biological Hazard", "Critical", 42),
    (r"\b(rat|rats|mouse|mice|rodent\w*|droppings|feces|cockroach\w*|roach\w*|maggot\w*|worm\w*|insect\w*|flies|fly\s+infest\w*|ant\s+infest\w*|pest\s+infest\w*)\b",
     "Pest or Vermin Infestation", "Pest Control", "Critical", 38),
    (r"\b(mold\w*|mould\w*|fungus|rotten|spoiled|rancid|putrid|decompos\w*|ferment\w*\s+odor|green\s+fuzz)\b",
     "Visible Mold or Spoiled Food", "Food Quality", "Critical", 35),
    (r"\b(glass|metal\s+shard\w*|plastic\s+piece\w*|razor|nail|wire|hair\s+in\s+food|foreign\s+object\w*|foreign\s+body|bleach|chemical\s+smell|pesticide|detergent\s+in)\b",
     "Foreign Object / Chemical Contamination", "Physical/Chemical", "Critical", 40),
    (r"\b(raw\s+chicken|raw\s+meat|undercooked\s+(?:chicken|meat|pork|egg|seafood)|cross[\s-]?contaminat\w*|blood\s+drip\w*)\b",
     "Cross-Contamination / Undercooked Risk", "Food Handling", "Critical", 30),
    (r"\b(expired|past\s+(?:its\s+)?expiry|out\s+of\s+date|sell[\s-]?by\s+date\s+passed|stale\s+product\w*|relabeled\s+expir\w*|tampered\s+seal)\b",
     "Expired or Tampered Food Product", "Shelf Life & Labeling", "Critical", 28),
    (r"\b(sewage|drain\s+overflow|standing\s+water|no\s+running\s+water|contaminated\s+water|dirty\s+ice|unsafe\s+water)\b",
     "Water / Sewage Sanitation Hazard", "Facility Sanitation", "Critical", 36),

    # Major hygiene, temperature, and operational issues
    (r"\b(no\s+refrigerat\w*|warm\s+fridge|fridge\s+(?:broken|not\s+cold)|temperature\s+abuse|thaw\w*\s+at\s+room|unrefrigerated|lukewarm\s+(?:milk|meat|food)|broken\s+freezer|freezer\s+broken)\b",
     "Temperature Control Failure", "Cold Chain", "Major", 22),
    (r"\b(dirty\s+kitchen|filthy|grease\s+buildup|grime|unsanitary|unhygienic|unclean\s+(?:table|surface|utensil|equipment|floor|counter)|sticky\s+floor|foul\s+odor|bad\s+smell|stinky)\b",
     "Unclean Kitchen / Equipment", "Hygiene & Sanitation", "Major", 19),
    (r"\b(no\s+gloves|bare\s+hand\w*|not\s+wash\w*\s+hands|unwashed\s+hands|no\s+hairnet|smoking\s+in\s+kitchen|cough\w*\s+on\s+food|sick\s+staff|dirty\s+apron)\b",
     "Improper Staff Hygiene Practices", "Personal Hygiene", "Major", 18),
    (r"\b(garbage|trash\s+overflow|open\s+bin\w*|waste\s+near\s+food|improper\s+waste|no\s+lid\s+on\s+trash)\b",
     "Improper Waste Disposal", "Waste Management", "Major", 15),
    (r"\b(allergen\w*\s+missing|no\s+allergen|undeclared\s+(?:peanut|nut|milk|gluten|soy|shellfish)|allergic\s+reaction)\b",
     "Allergen Labeling / Exposure Risk", "Allergen Safety", "Major", 24),
    (r"\b(no\s+license|expired\s+license|unlicensed|missing\s+permit|no\s+health\s+certificate|failed\s+audit|unlabeled\s+container\w*|missing\s+label\w*)\b",
     "Licensing or Documentation Lapse", "Compliance & Records", "Major", 17),

    # Minor issues / improvement opportunities
    (r"\b(minor\s+issue\w*|needs?\s+improvement|small\s+crack|peeling\s+paint|dim\s+lighting|cluttered|needs?\s+cleaning|slight\s+odor|missing\s+log\w*|incomplete\s+record\w*|slow\s+service|disorganized|worn\s+gasket|rust\s+spot|dusty|follow[\s-]?up\s+needed)\b",
     "Minor Maintenance or Documentation Gap", "Maintenance", "Minor", 11),
    (r"\b(missing\s+sign\w*|handwash\w*\s+sign|soap\s+low|paper\s+towel\s+empty|minor\s+spill|storage\s+near\s+floor|stacked\s+too\s+high|cracked\s+tile|chipped\s+plate)\b",
     "Minor Operational Deficiency", "Operations", "Minor", 9),
    (r"\b(warm\s+wait|slightly\s+cool|could\s+be\s+cleaner|needs?\s+re[\s-]?organization|partial\s+compliance|minor\s+violation\w*)\b",
     "Area Identified for Improvement", "Quality Assurance", "Minor", 10),

    # Positive compliance indicators (reduce risk)
    (r"\b(clean\s+kitchen|spotless|sanitary|hygienic|well[\s-]?maintained|no\s+issues?\s+found|no\s+violation\w*|fully\s+compliant|passed\s+inspection|excellent\s+hygiene)\b",
     "Strong Sanitation & Compliance", "Compliance Verified", "Positive", -24),
    (r"\b(proper\s+temperature\w*|cold\s+chain\s+intact|fresh\s+ingredients?|properly\s+stored|labeled\s+correctly|sealed\s+properly|fifo\s+followed)\b",
     "Proper Storage & Temperature Control", "Food Handling", "Positive", -18),
    (r"\b(valid\s+license|up[\s-]?to[\s-]?date\s+permit|gloves\s+and\s+hairnet\w*|staff\s+trained|handwashing\s+station\s+stocked|pest[\s-]?free|no\s+pests?)\b",
     "Valid Permits & Staff Compliance", "Documentation & Staff", "Positive", -16),
    (r"\b(safe\s+to\s+eat|good\s+quality|followed\s+protocol\w*|routine\s+check\s+passed|satisfactory|compliant)\b",
     "Satisfactory Inspection Indicators", "General Compliance", "Positive", -14),
]

CATEGORY_BASE_RISK: dict[str, int] = {
    "Foodborne Illness": 22,
    "Contamination / Foreign Object": 20,
    "Pest Infestation": 22,
    "Expired / Spoiled Food": 18,
    "Hygiene & Sanitation": 12,
    "Temperature / Storage": 10,
    "Allergen / Labeling": 10,
    "Licensing / Permit": 8,
    "Routine Inspection": 0,
    "General Complaint": 6,
}


def _negated_nearby(text: str, start: int) -> bool:
    """Return True if a simple negation precedes the matched phrase."""
    window = text[max(0, start - 22):start].lower()
    return bool(re.search(r"\b(no|not|without|free\s+of|zero|none|never)\s+(?:\w+\s+)?$", window))


def _clamp(value: float, low: int, high: int) -> int:
    return int(max(low, min(high, round(value))))


def analyze_report(
    report_text: str,
    category: str = "General Complaint",
    establishment: str = "",
) -> dict[str, Any]:
    """
    Analyze a food safety complaint or inspection report text.
    Uses local weighted NLP rules and optionally refines with Gemini API
    if GEMINI_API_KEY is configured in the environment.
    """
    text = (report_text or "").strip()
    if not text:
        return {
            "verdict": "Needs Improvement",
            "risk_score": 50,
            "confidence": 55,
            "summary": "Insufficient report text provided. Add specific details about food condition, hygiene, storage temperature, or staff practices for a reliable AI check.",
            "findings": [],
            "recommendations": [
                "Provide detailed observations including date, time, food item, and location.",
                "Schedule a preliminary verification check by an assigned inspector.",
            ],
            "engine": "FoodSafety Local AI v1.0",
        }

    score = CATEGORY_BASE_RISK.get(category, 6)
    findings: list[dict[str, Any]] = []
    critical_hits = 0
    major_hits = 0
    minor_hits = 0
    positive_hits = 0

    for pattern, label, finding_cat, severity, weight in RISK_RULES:
        matches = []
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            term = match.group(0).strip().lower()
            # Skip negated risk matches (e.g. "no rats", "without mold")
            if weight > 0 and _negated_nearby(text, match.start()):
                continue
            if term not in matches:
                matches.append(term)

        if not matches:
            continue

        # Additional unique mentions add modest diminishing extra weight
        bonus = min(len(matches) - 1, 2) * (4 if weight > 0 else -3)
        effective_weight = weight + bonus
        score += effective_weight

        if severity == "Critical":
            critical_hits += 1
        elif severity == "Major":
            major_hits += 1
        elif severity == "Minor":
            minor_hits += 1
        else:
            positive_hits += 1

        findings.append(
            {
                "label": label,
                "category": finding_cat,
                "severity": severity,
                "matched_terms": matches[:4],
                "weight": effective_weight,
            }
        )

    # Extra contextual boosters
    word_count = len(text.split())
    lower_text = text.lower()
    if any(w in lower_text for w in ("urgent", "immediately", "emergency", "severe", "multiple customers", "hospital")):
        score += 10
    if positive_hits >= 2 and critical_hits == 0 and major_hits == 0:
        score = min(score, 26)
    if critical_hits >= 1 and positive_hits == 0:
        score = max(score, 68)
    if critical_hits >= 2:
        score = max(score, 84)

    # Default neutral baseline if no rules matched
    if not findings:
        score = max(25, min(55, 38 + CATEGORY_BASE_RISK.get(category, 0)))

    risk_score = _clamp(score, 4, 98)

    # Map risk score -> verdict
    if risk_score >= 62 or critical_hits >= 1 and risk_score >= 52:
        verdict = "Fail"
    elif risk_score >= 30 or major_hits >= 1 or minor_hits >= 1:
        verdict = "Needs Improvement"
    else:
        verdict = "Pass"

    # Confidence estimation from signal density & report length
    signal_count = len(findings)
    confidence = 62 + min(signal_count * 7, 25) + (8 if word_count >= 18 else (4 if word_count >= 8 else 0))
    if critical_hits >= 1 and positive_hits >= 1:
        confidence -= 8  # mixed signals slightly lower confidence
    confidence = _clamp(confidence, 58, 97)

    # Build actionable recommendations
    recommendations: list[str] = []
    if verdict == "Fail":
        recommendations.append("Issue an immediate safety notice and prioritize an on-site food safety inspection within 24 hours.")
        if any(f["category"] == "Biological Hazard" for f in findings):
            recommendations.append("Collect food and surface swab samples for laboratory pathogen testing and notify public health officials.")
        if any(f["category"] == "Pest Control" for f in findings):
            recommendations.append("Suspend affected prep areas until licensed pest control remediation and deep sanitization are verified.")
        if any(f["category"] in ("Food Quality", "Shelf Life & Labeling") for f in findings):
            recommendations.append("Quarantine and dispose of all spoiled, moldy, or expired inventory with documented disposal logs.")
        if any(f["category"] == "Physical/Chemical" for f in findings):
            recommendations.append("Halt the suspect batch immediately and audit ingredient storage and equipment integrity.")
        recommendations.append("Require a corrective action plan (CAP) and full re-inspection before restoring compliant status.")
    elif verdict == "Needs Improvement":
        recommendations.append("Issue a corrective notice detailing specific deficiencies with a 7-to-14-day follow-up inspection window.")
        if any(f["category"] == "Cold Chain" for f in findings):
            recommendations.append("Calibrate refrigeration units and maintain twice-daily temperature logs (<= 4°C cold, >= 60°C hot).")
        if any(f["category"] in ("Hygiene & Sanitation", "Personal Hygiene") for f in findings):
            recommendations.append("Conduct mandatory staff hygiene refresher training and increase surface sanitization frequency.")
        if any(f["category"] in ("Compliance & Records", "Allergen Safety") for f in findings):
            recommendations.append("Verify valid food business licensing, allergen disclosures, and staff health certificates.")
        if any(f["category"] in ("Maintenance", "Operations", "Waste Management") for f in findings):
            recommendations.append("Complete listed facility repairs, waste-lid replacements, and storage organization upgrades.")
        recommendations.append("Document photo evidence of completed improvements prior to closing the complaint.")
    else:
        recommendations.append("Record inspection result as Compliant (Pass) in the department registry.")
        recommendations.append("Continue routine periodic monitoring per the standard annual risk schedule.")
        recommendations.append("Share commendation or compliance certificate summary with the establishment.")

    # Sort findings by severity importance
    sev_rank = {"Critical": 0, "Major": 1, "Minor": 2, "Positive": 3}
    findings.sort(key=lambda item: (sev_rank.get(item["severity"], 4), -abs(item["weight"])))

    target = f' for "{establishment}"' if establishment else ""
    if verdict == "Fail":
        summary = (
            f"AI Screening Verdict: FAIL (Risk {risk_score}/100){target}. "
            f"Detected {critical_hits} critical, {major_hits} major, and {minor_hits} minor risk indicator(s). "
            "Immediate food safety department intervention and formal on-site verification are recommended."
        )
    elif verdict == "Needs Improvement":
        summary = (
            f"AI Screening Verdict: NEEDS IMPROVEMENT (Risk {risk_score}/100){target}. "
            f"Detected {major_hits} major and {minor_hits} minor deficiency indicator(s). "
            "The establishment does not show immediate critical danger but requires corrective action and follow-up review."
        )
    else:
        summary = (
            f"AI Screening Verdict: PASS (Risk {risk_score}/100){target}. "
            f"Identified {positive_hits} positive compliance indicator(s) with no critical violations detected. "
            "Maintain standard routine monitoring."
        )

    result: dict[str, Any] = {
        "verdict": verdict,
        "risk_score": risk_score,
        "confidence": confidence,
        "summary": summary,
        "findings": findings[:10],
        "recommendations": recommendations[:5],
        "engine": "FoodSafety Local AI v1.0",
    }

    # Optional Gemini API enhancement if user provides GEMINI_API_KEY
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        ai_override = _try_gemini_enrichment(api_key, text, category, establishment, result)
        if ai_override:
            return ai_override

    return result


def _try_gemini_enrichment(
    api_key: str,
    text: str,
    category: str,
    establishment: str,
    fallback: dict[str, Any],
) -> dict[str, Any] | None:
    """Optional cloud LLM refinement when GEMINI_API_KEY is explicitly configured."""
    prompt = (
        "You are a Food Safety Department inspection AI. Analyze this report and return ONLY JSON "
        'with keys: "verdict" ("Pass", "Needs Improvement", or "Fail"), "risk_score" (0-100 integer), '
        '"confidence" (55-99 integer), "summary" (2 concise sentences), and "recommendations" (list of 3 short strings).\n'
        f"Establishment: {establishment or 'Unspecified'}\n"
        f"Category: {category}\n"
        f"Report: {text[:2500]}"
    )
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        raw = data["candidates"][0]["content"]["parts"][0]["text"]
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
        parsed = json.loads(cleaned)
        if parsed.get("verdict") in ("Pass", "Needs Improvement", "Fail"):
            return {
                "verdict": parsed["verdict"],
                "risk_score": _clamp(float(parsed.get("risk_score", fallback["risk_score"])), 0, 100),
                "confidence": _clamp(float(parsed.get("confidence", fallback["confidence"])), 55, 99),
                "summary": str(parsed.get("summary", fallback["summary"])),
                "findings": fallback["findings"],
                "recommendations": [str(r) for r in parsed.get("recommendations", fallback["recommendations"])][:5],
                "engine": "Gemini AI + FoodSafety Rules",
            }
    except Exception:
        return None
    return None
