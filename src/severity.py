import re

CRITICAL_KEYWORDS = [
    "gdpr", "hipaa", "pci", "regulatory", "law",
    "legal requirement", "breach", "72 hours",
    "unauthorized", "personal data"
]

HIGH_RISK_KEYWORDS = [
    "encryption", "access control", "role-based",
    "audit", "logging", "security"
]

LOW_RISK_KEYWORDS = [
    "format", "grammar", "typo", "wording",
    "clarification", "example"
]


def calculate_severity(old_text: str, new_text: str) -> dict:
    signals = {
        "critical_hits": [],
        "high_hits": [],
        "low_hits": [],
        "text_change_ratio": 0.0
    }

    old_len = len(old_text or "")
    new_len = len(new_text or "")
    if old_len:
        signals["text_change_ratio"] = abs(new_len - old_len) / old_len

    combined = f"{old_text}\n{new_text}".lower()

    for k in CRITICAL_KEYWORDS:
        if re.search(rf"\b{k}\b", combined):
            signals["critical_hits"].append(k)

    for k in HIGH_RISK_KEYWORDS:
        if re.search(rf"\b{k}\b", combined):
            signals["high_hits"].append(k)

    for k in LOW_RISK_KEYWORDS:
        if re.search(rf"\b{k}\b", combined):
            signals["low_hits"].append(k)

    if signals["critical_hits"]:
        level = "critical"
    elif signals["high_hits"] or signals["text_change_ratio"] > 0.25:
        level = "high"
    elif signals["low_hits"] and signals["text_change_ratio"] < 0.1:
        level = "low"
    else:
        level = "medium"

    return {
        "impact_level": level,
        "signals": signals
    }
