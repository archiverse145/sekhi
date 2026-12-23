"""Ask a Sarvam chat model what the user meant; fall back to keywords."""

import httpx

from app.services.intent_matcher import IntentMatch, match_intent

QUESTIONS = {
    "screen2": (
        "Do you already have a registration?",
        {
            "A": "already has a Udyam registration",
            "B": "has an old registration: EM-II, UAM, Udyog Aadhaar or other MSME Ministry one, but not Udyam",
            "C": "has no registration, or has not made Udyam yet, or wants to make one",
            "D": "not sure, or says they have a registration without saying which",
        },
    ),
    "screen2d": (
        "Which certificate or number do you have?",
        {
            "udyam": "Udyam",
            "uam": "UAM or Udyog Aadhaar",
            "em2": "EM-II",
            "another": "some other MSME Ministry registration",
            "none": "nothing",
        },
    ),
    "screen3": (
        "Select your business type",
        {"micro": "Micro", "small": "Small", "medium": "Medium"},
    ),
}


async def understand(client, screen: str, transcript: str, english_text: str = "") -> IntentMatch:
    if screen in QUESTIONS and transcript:
        question, options = QUESTIONS[screen]
        rules = "\n".join(f"{code} = {meaning}" for code, meaning in options.items())
        system = (
            f"A user in India was asked: '{question}'. They answer in Hindi, English or Hinglish.\n"
            f"Pick what they meant:\n{rules}\n"
            "unknown = none of these or unclear\n"
            "Reply with the code only."
        )
        try:
            url = f"{client._settings.sarvam_base_url.rstrip('/')}/v1/chat/completions"
            body = {
                "model": "sarvam-105b-conversations",
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": transcript},
                ],
                "temperature": 0,
                "max_tokens": 20,
                "reasoning_effort": None,
            }
            async with httpx.AsyncClient(timeout=10) as http:
                response = await http.post(url, json=body, headers=client._headers())
            response.raise_for_status()
            answer = response.json()["choices"][0]["message"]["content"]
            answer = answer.strip(" .\"'`*\n").lower()
            for code, meaning in options.items():
                if answer == code.lower():
                    return IntentMatch(code, meaning, "high")
            if answer == "unknown":
                return IntentMatch(None, None, "none")
            print("Unexpected model answer:", answer)
        except Exception as exc:
            print("Intent model failed, using keywords:", exc)

    return match_intent(screen=screen, transcript=transcript, english_text=english_text)