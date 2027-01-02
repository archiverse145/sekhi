"""Multilingual canonicalizer upstream of the local Hinglish regex parser.

NOTE: `fssai_hinglish_parser.parse_hinglish_utterance` is intentionally kept
Latin-only so `run_stress_eval.py` continues to honestly disclose the raw regex
parser limitation (15/16, HI-DV Devanagari failure without upstream Translate).

This module runs UPSTREAM in the API pipeline across all 11 wired Sarvam
languages:
  1. Detects non-Latin Indic script.
  2. When SARVAM_API_KEY is configured, calls Sarvam Translate -> en-IN.
  3. When SARVAM_API_KEY is missing, applies a transparent offline canonical
     fallback mapping common Indic digits/numerals/business terms so native-script
     input (e.g., Devanagari "अस्सी लाख") still resolves cleanly in the UI.
"""
import re
from typing import Any, Dict

from app.services.sarvam_client import (
    SUPPORTED_LANGUAGES,
    SarvamAPIError,
    SarvamClient,
    SarvamNotConfiguredError,
)

# Unicode ranges for Indic scripts wired in Sekhi
INDIC_SCRIPT_RANGES = [
    ("hi-IN", re.compile(r"[\u0900-\u097F]")),  # Devanagari (Hindi/Marathi)
    ("bn-IN", re.compile(r"[\u0980-\u09FF]")),  # Bengali
    ("pa-IN", re.compile(r"[\u0A00-\u0A7F]")),  # Gurmukhi (Punjabi)
    ("gu-IN", re.compile(r"[\u0A80-\u0AFF]")),  # Gujarati
    ("od-IN", re.compile(r"[\u0B00-\u0B7F]")),  # Odia
    ("ta-IN", re.compile(r"[\u0B80-\u0BFF]")),  # Tamil
    ("te-IN", re.compile(r"[\u0C00-\u0C7F]")),  # Telugu
    ("kn-IN", re.compile(r"[\u0C80-\u0CFF]")),  # Kannada
    ("ml-IN", re.compile(r"[\u0D00-\u0D7F]")),  # Malayalam
]

# Indic digit -> ASCII digit translation table
INDIC_DIGITS = str.maketrans(
    "०१२३४५६७८९"  # Devanagari
    "০১২৩৪৫৬৭৮৯"  # Bengali
    "੦੧੨੩੪੫੬੭੮੯"  # Gurmukhi
    "૦૧૨૩૪૫૬૭૮૯"  # Gujarati
    "୦୧୨୩୪୫୬୭୮୯"  # Odia
    "௦௧௨௩௪௫௬௭௮௯"  # Tamil
    "౦౧౨౩౪౫౬౭౮౯"  # Telugu
    "೦೧೨೩೪೫೬೭೮೯"  # Kannada
    "൦൧൨൩൪൫൬൭൮൯",  # Malayalam
    "0123456789" * 9,
)

# High-value phrase replacements for offline fallback when SARVAM_API_KEY is missing
OFFLINE_PHRASE_MAP = [
    # Devanagari (Hindi / Marathi)
    ("एक करोड़ अस्सी लाख", "1 crore 80 lakh"),
    ("डेढ़ करोड़", "1.5 crore"),
    ("ढाई करोड़", "2.5 crore"),
    ("सवा करोड़", "1.25 crore"),
    ("अस्सी लाख", "80 lakh"),
    ("अठारह लाख", "18 lakh"),
    ("पंद्रह लाख", "15 lakh"),
    ("पचास लाख", "50 lakh"),
    ("तेरह लाख", "13 lakh"),
    ("तीस लाख", "30 lakh"),
    ("साठ लाख", "60 lakh"),
    ("सत्तर लाख", "70 lakh"),
    ("नब्बे लाख", "90 lakh"),
    ("चालीस लाख", "40 lakh"),
    ("बीस लाख", "20 lakh"),
    ("दस लाख", "10 lakh"),
    ("पच्चीस लाख", "25 lakh"),
    ("पचास करोड़", "50 crore"),
    ("पांच करोड़", "5 crore"),
    ("दो करोड़", "2 crore"),
    ("एक करोड़", "1 crore"),
    ("कभी-कभी", "kabhi-kabhi"),
    ("कभी कभी", "kabhi kabhi"),
    ("कैटरिंग नहीं", "catering nahi"),
    ("शादी कैटरिंग", "shaadi catering"),
    ("शादी", "shaadi"),
    ("कैटरिंग", "catering"),
    ("नमकीन", "namkeen"),
    ("भुजिया", "bhujia"),
    ("डेयरी", "dairy"),
    ("दूध", "dairy milk"),
    ("किराना", "kirana"),
    ("टर्नओवर", "turnover"),
    ("यूपी", "UP"),
    ("उत्तर प्रदेश", "Uttar Pradesh"),
    ("लखनऊ", "Lucknow"),
    ("कानपुर", "Kanpur"),
    ("वाराणसी", "Varanasi"),
    ("महाराष्ट्र", "Maharashtra"),
    ("पुणे", "Pune"),
    ("मुंबई", "Mumbai"),
    ("दिल्ली", "Delhi"),
    ("गुजरात", "Gujarat"),
    ("कर्नाटक", "Karnataka"),
    ("बेंगलुरु", "Bengaluru"),
    ("लाख", "lakh"),
    ("करोड़", "crore"),
    ("किलो", "kg"),
    ("लीटर", "litre"),
    ("रोज़ाना", "rozana"),
    ("रोजाना", "rozana"),
    ("रोज", "roz"),
    ("नहीं", "nahi"),
    ("गलत", "galat"),
    ("रजिस्ट्रेशन चाहिए", "registration chahiye"),
    ("फॉर्म ए चाहिए", "form a chahiye"),
    ("ऑनलाइन", "online"),
    ("एक्सपोर्ट", "export"),
    ("निर्यात", "export"),
    # Bengali
    ("আশি লক্ষ", "80 lakh"),
    ("আশি লাখ", "80 lakh"),
    ("লক্ষ", "lakh"),
    ("লাখ", "lakh"),
    ("কোটি", "crore"),
    ("কিলো", "kg"),
    ("কেজি", "kg"),
    ("নমকিন", "namkeen"),
    ("ক্যাটারিং", "catering"),
    # Tamil
    ("எண்பது லட்சம்", "80 lakh"),
    ("லட்சம்", "lakh"),
    ("கோடி", "crore"),
    ("கிலோ", "kg"),
    ("கெட்டரிங்", "catering"),
    ("கேட்டரிங்", "catering"),
    # Telugu
    ("ఎనభై లక్షల", "80 lakh"),
    ("ఎనభై లక్షలు", "80 lakh"),
    ("లక్షల", "lakh"),
    ("లక్షలు", "lakh"),
    ("కోట్ల", "crore"),
    ("కోట్లు", "crore"),
    ("కిలో", "kg"),
    # Gujarati
    ("એંસી લાખ", "80 lakh"),
    ("લાખ", "lakh"),
    ("કરોડ", "crore"),
    ("કિલો", "kg"),
    ("નમકીન", "namkeen"),
    # Kannada
    ("ಎಂಬತ್ತು ಲಕ್ಷ", "80 lakh"),
    ("ಲಕ್ಷ", "lakh"),
    ("ಕೋಟಿ", "crore"),
    ("ಕಿಲೋ", "kg"),
    # Malayalam
    ("എൺപത് ലക്ഷം", "80 lakh"),
    ("ലക്ഷം", "lakh"),
    ("കോടി", "crore"),
    ("കിലോ", "kg"),
    # Punjabi
    ("ਅੱਸੀ ਲੱਖ", "80 lakh"),
    ("ਲੱਖ", "lakh"),
    ("ਕਰੋੜ", "crore"),
    ("ਕਿਲੋ", "kg"),
    # Odia
    ("ଅଶୀ ଲକ୍ଷ", "80 lakh"),
    ("ଲକ୍ଷ", "lakh"),
    ("କୋଟି", "crore"),
    ("କିଲୋ", "kg"),
    # Marathi extras
    ("ऐंशी लाख", "80 lakh"),
    ("कोटी", "crore"),
]


def detect_script_language(text: str, hint_language_code: str | None = None) -> tuple[bool, str]:
    """Return (has_indic_script, detected_language_code)."""
    for code, pat in INDIC_SCRIPT_RANGES:
        if pat.search(text):
            if hint_language_code and hint_language_code in SUPPORTED_LANGUAGES and hint_language_code != "en-IN":
                # Keep Marathi/Hindi distinction when user picked mr-IN
                if code == "hi-IN" and hint_language_code == "mr-IN":
                    return True, "mr-IN"
            return True, code
    return False, (hint_language_code if hint_language_code in SUPPORTED_LANGUAGES else "en-IN")


def canonicalize_native_script_offline(text: str) -> str:
    """Best-effort offline transliteration/mapping for Indic scripts without API key."""
    out = text.translate(INDIC_DIGITS)
    for src, dst in OFFLINE_PHRASE_MAP:
        if src in out:
            out = out.replace(src, f" {dst} ")
    out = re.sub(r"\s+", " ", out).strip()
    return out


async def canonicalize_utterance(
    text: str,
    client: SarvamClient | None = None,
    source_language_code: str | None = None,
) -> Dict[str, Any]:
    """Translate native-script utterance to canonical English/Hinglish text for parsing."""
    has_indic, detected_lang = detect_script_language(text, source_language_code)

    if not has_indic:
        return {
            "original_text": text,
            "canonical_text": text,
            "detected_language": detected_lang,
            "translation_used": False,
            "translation_mode": "passthrough",
            "translation_note": "Latin/Hinglish input parsed directly.",
        }

    # Try Sarvam Translate first when API key is configured
    if client is not None and client._settings.has_sarvam_key:
        try:
            translated = await client.translate_text(text, detected_lang, "en-IN")
            return {
                "original_text": text,
                "canonical_text": translated,
                "detected_language": detected_lang,
                "translation_used": True,
                "translation_mode": "sarvam_translate",
                "translation_note": f"Translated from {SUPPORTED_LANGUAGES.get(detected_lang, detected_lang)} via Sarvam Translate.",
            }
        except (SarvamNotConfiguredError, SarvamAPIError):
            pass

    # Graceful offline fallback when SARVAM_API_KEY is missing or API unreachable
    canonical = canonicalize_native_script_offline(text)
    return {
        "original_text": text,
        "canonical_text": canonical,
        "detected_language": detected_lang,
        "translation_used": canonical != text,
        "translation_mode": "offline_canonical_fallback",
        "translation_note": (
            f"SARVAM_API_KEY not configured — used offline {SUPPORTED_LANGUAGES.get(detected_lang, detected_lang)} "
            "canonical number/term fallback (connect Sarvam Translate for full 11-language coverage)."
        ),
    }
