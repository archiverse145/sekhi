"""Rule-based voice intent matcher for Screens 2, 2D, and 3."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class IntentMatch:
    """Result of matching a spoken transcript to a screen choice."""

    option: str | None
    label: str | None
    confidence: str


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s\u0900-\u097F-]", " ", text.lower())).strip()


def match_screen2_intent(transcript: str, english_text: str = "") -> IntentMatch:
    """Match spoken input on Screen 2 (existing registration question)."""
    combined = f"{_normalize(transcript)} {_normalize(english_text)}"

    # Check "Not sure" first so "not sure if udyam" doesn't prematurely match A
    not_sure_terms = (
        "not sure",
        "don t know",
        "dont know",
        "unsure",
        "confused",
        "option d",
        "pata nahi",
        "maloom nahi",
        "पता नहीं",
        "मालूम नहीं",
        "निश्चित नहीं",
    )
    if any(term in combined for term in not_sure_terms):
        return IntentMatch("D", "Not sure", "high")

    no_reg_terms = (
        "no registration",
        "none",
        "nothing",
        "don t have",
        "dont have",
        "do not have",
        "never registered",
        "new business",
        "first time",
        "option c",
        "nahi hai",
        "koi nahi",
        "पंजीकरण नहीं",
        "कोई नहीं",
        "नहीं है",
    )
    if any(term in combined for term in no_reg_terms):
        return IntentMatch("C", "No registration", "high")

    legacy_terms = (
        "em ii",
        "em-ii",
        "em2",
        "em 2",
        "uam",
        "udyog aadhaar",
        "udyog aadhar",
        "other ministry",
        "old registration",
        "option b",
        "यूएएम",
        "ईएम",
        "उद्योग आधार",
    )
    if any(term in combined for term in legacy_terms):
        return IntentMatch(
            "B", "EM-II, UAM or other Ministry of MSME registration", "high"
        )

    udyam_terms = (
        "udyam",
        "udyama",
        "udhyam",
        "option a",
        "उद्यम",
    )
    
    if any(term in combined for term in udyam_terms):
        return IntentMatch("A", "Udyam", "high")

    if re.search(r"\b(yes|have one|already)\b", combined):
        return IntentMatch("D", "Not sure", "medium")
    if re.search(r"\b(no|nope|nahi)\b", combined):
        return IntentMatch("C", "No registration", "medium")

    return IntentMatch(None, None, "none")


def match_screen2d_intent(transcript: str, english_text: str = "") -> IntentMatch:
    """Match spoken input on Screen 2D ('which certificate or number do you have?')."""
    combined = f"{_normalize(transcript)} {_normalize(english_text)}"

    if any(t in combined for t in ("none", "no certificate", "nothing", "nahi", "कोई नहीं")):
        return IntentMatch("none", "None", "high")
    if any(t in combined for t in ("uam", "udyog aadhaar", "udyog aadhar", "यूएएम")):
        return IntentMatch("uam", "UAM", "high")
    if any(t in combined for t in ("em ii", "em-ii", "em2", "em 2", "ईएम")):
        return IntentMatch("em2", "EM-II", "high")
    if any(t in combined for t in ("udyam", "udhyam", "उद्यम")):
        return IntentMatch("udyam", "Udyam", "high")
    if any(t in combined for t in ("another", "other", "different", "अन्य")):
        return IntentMatch("other", "Another", "high")

    return IntentMatch(None, None, "none")


def match_screen3_intent(transcript: str, english_text: str = "") -> IntentMatch:
    """Match spoken business category on Screen 3 (Micro / Small / Medium)."""
    combined = f"{_normalize(transcript)} {_normalize(english_text)}"

    if any(t in combined for t in ("micro", "sukshma", "sookshma", "सूक्ष्म")):
        return IntentMatch("micro", "Micro", "high")
    if any(t in combined for t in ("medium", "madhyam", "मध्यम")):
        return IntentMatch("medium", "Medium", "high")
    if any(t in combined for t in ("small", "laghu", "chota", "chhota", "लघु", "छोटा")):
        return IntentMatch("small", "Small", "high")

    return IntentMatch(None, None, "none")


def match_intent(screen: str, transcript: str, english_text: str = "") -> IntentMatch:
    """Dispatch voice intent matching based on active screen identifier."""
    if screen == "screen2":
        return match_screen2_intent(transcript, english_text)
    if screen == "screen2d":
        return match_screen2d_intent(transcript, english_text)
    if screen == "screen3":
        return match_screen3_intent(transcript, english_text)
    return IntentMatch(None, None, "none")
