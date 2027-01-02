"""Hinglish and Indian-numeral slot parser for Sekhi FSSAI voice/text intake."""
import re
from typing import Any, Dict, List

NUMBER_WORDS = {
    "ek": 1, "one": 1, "do": 2, "two": 2, "teen": 3, "three": 3,
    "char": 4, "chaar": 4, "four": 4, "paanch": 5, "panch": 5, "five": 5,
    "chhe": 6, "six": 6, "saat": 7, "seven": 7, "aath": 8, "eight": 8,
    "nau": 9, "nine": 9, "das": 10, "ten": 10, "pandrah": 15, "fifteen": 15,
    "atharah": 18, "eighteen": 18, "bees": 20, "twenty": 20,
    "pachees": 25, "twenty five": 25, "tees": 30, "thirty": 30,
    "chalis": 40, "forty": 40, "pachas": 50, "fifty": 50,
    "saath": 60, "sixty": 60, "sattar": 70, "seventy": 70,
    "assi": 80, "eighty": 80, "nabbe": 90, "ninety": 90,
    "sau": 100, "hundred": 100,
    "dedh": 1.5, "dhai": 2.5, "sawa": 1.25,
}

LOOKALIKE_NUMBERS = {18, 80, 15, 50, 13, 30, 14, 40, 16, 60, 17, 70, 19, 90}

STATE_MAP = {
    "up": "UP", "uttar pradesh": "UP", "lucknow": "UP", "kanpur": "UP", "varanasi": "UP",
    "maharashtra": "MH", "pune": "MH", "mumbai": "MH",
    "karnataka": "KA", "bengaluru": "KA", "bangalore": "KA",
    "delhi": "DL", "gujarat": "GJ", "rajasthan": "RJ", "bihar": "BR",
}

KOB_KEYWORDS = {
    "namkeen_manufacturing": ["namkeen", "bhujia", "sev", "snacks", "farsan", "chips", "papad", "bakery", "mithai", "halwai"],
    "dairy": ["dairy", "doodh", "milk", "paneer", "ghee", "curd"],
    "catering": ["catering", "caterer", "shaadi", "banquet", "tiffin", "canteen"],
    "cloud_kitchen_catering": ["cloud kitchen", "swiggy", "zomato", "home kitchen", "tiffin delivery"],
    "retail_kirana": ["kirana", "grocery", "dukaan", "retail", "store"],
}


def _extract_turnover_inr(text: str) -> Dict[str, Any]:
    low = text.lower().replace(",", "").replace("₹", " ")
    is_correction = any(w in low for w in ["nahi", "galat", "actually", "badal", "change", "ab "])

    m_compound = re.search(r"(ek|1)\s*crore\s*(assi|80|pachas|50|bees|20|tees|30)\s*lakh", low)
    if m_compound:
        cr_val = NUMBER_WORDS.get(m_compound.group(1), 1)
        lk_val = NUMBER_WORDS.get(m_compound.group(2), 0) if not m_compound.group(2).isdigit() else float(m_compound.group(2))
        val = int((cr_val * 10_000_000) + (lk_val * 100_000))
        return {"turnover_inr": val, "is_correction": is_correction, "lookalike_flag": False}

    matches = list(re.finditer(r"(\d+(?:\.\d+)?)\s*(lakh|lac|lakhs|crore|cr|crores)\b", low))
    if matches:
        last = matches[-1]
        num = float(last.group(1))
        unit = last.group(2)
        mult = 10_000_000 if unit.startswith("c") else 100_000
        lookalike = unit.startswith("l") and num in LOOKALIKE_NUMBERS
        return {"turnover_inr": int(num * mult), "is_correction": is_correction, "lookalike_flag": lookalike}

    word_pat = "|".join(sorted(NUMBER_WORDS.keys(), key=len, reverse=True))
    w_matches = list(re.finditer(rf"\b({word_pat})\s*(lakh|lac|lakhs|crore|cr|crores)\b", low))
    if w_matches:
        last = w_matches[-1]
        num = float(NUMBER_WORDS[last.group(1)])
        unit = last.group(2)
        mult = 10_000_000 if unit.startswith("c") else 100_000
        lookalike = unit.startswith("l") and num in LOOKALIKE_NUMBERS
        return {"turnover_inr": int(num * mult), "is_correction": is_correction, "lookalike_flag": lookalike}

    return {"turnover_inr": None, "is_correction": is_correction, "lookalike_flag": False}


def _extract_capacity_kg(text: str) -> Any:
    low = text.lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(kg|kilo|kilogram|litre|liter|litres|l)\b\s*(?:per\s*day|daily|roz|rozana|/day)?", low)
    if m:
        return float(m.group(1))
    return None


def parse_hinglish_utterance(text: str) -> Dict[str, Any]:
    """Parse Hinglish business description into structured FSSAI slots."""
    low = text.lower()
    extracted: Dict[str, Any] = {}
    warnings: List[str] = []

    t_info = _extract_turnover_inr(text)
    if t_info["turnover_inr"] is not None:
        extracted["annual_turnover_inr"] = t_info["turnover_inr"]
        if t_info["lookalike_flag"]:
            warnings.append("Lookalike number detected (e.g., 18 vs 80 lakh) — read-back confirmation required.")

    cap = _extract_capacity_kg(text)
    if cap is not None:
        extracted["daily_capacity_kg"] = cap

    for phrase, code in STATE_MAP.items():
        if re.search(rf"\b{re.escape(phrase)}\b", low):
            extracted["state"] = code
            break

    detected_kobs = [kob for kob, kws in KOB_KEYWORDS.items() if any(kw in low for kw in kws)]
    if "namkeen_manufacturing" in detected_kobs:
        extracted["primary_kob"] = "namkeen_manufacturing"
    elif detected_kobs:
        extracted["primary_kob"] = detected_kobs[0]

    if any(w in low for w in ["kabhi-kabhi", "kabhi kabhi", "sometimes", "occasional", "shadi", "shaadi"]):
        if any(w in low for w in ["catering", "cater", "khana", "event", "shaadi", "shadi"]):
            extracted["occasional_catering"] = "ambiguous"
    elif "no catering" in low or "catering nahi" in low or "sirf namkeen" in low:
        extracted["occasional_catering"] = "no"
    elif "catering" in low or "caterer" in low:
        extracted["occasional_catering"] = "yes"

    if any(w in low for w in ["amazon", "flipkart", "online", "e-commerce", "ecommerce", "pan india", "multi-state", "doosre state", "dusre rajya"]):
        extracted["interstate_or_ecommerce"] = True
    if any(w in low for w in ["export", "import", "railway", "airport"]):
        extracted["export_or_central_premises"] = True
    if any(w in low for w in ["registration chahiye", "want registration", "100 wala", "form a chahiye"]):
        extracted["requested_pathway"] = "registration"

    return {
        "extracted": extracted,
        "is_correction": t_info["is_correction"],
        "warnings": warnings,
    }
