SYSTEM_TARGET_KEYWORDS = {"system", "pc", "computer"}
SYSTEM_INFORMATION_KEYWORDS = {"usage", "status"}
ACTION_KEYWORDS = {"show", "display", "check", "get", "open"}
POLITE_KEYWORDS = {"please", "i", "need", "you", "to"}
ADDITIONAL_KEYWORDS = {"the"}
NEGATION_KEYWORDS = {"don't", "dont", "not", "never", "hide"}

ALLOWED_VOCABULARY = (
    SYSTEM_TARGET_KEYWORDS
    | SYSTEM_INFORMATION_KEYWORDS
    | ACTION_KEYWORDS
    | POLITE_KEYWORDS
    | ADDITIONAL_KEYWORDS
)


def normalize_prompt(prompt: str) -> list[str]:
    return prompt.lower().replace("’", "'").split()


def intent_recogniser(prompt: str) -> str:
    words = set(normalize_prompt(prompt))

    if words & NEGATION_KEYWORDS:
        return "UNKNOWN"

    if words - ALLOWED_VOCABULARY:
        return "UNKNOWN"

    if not words & SYSTEM_TARGET_KEYWORDS:
        return "UNKNOWN"

    if not words & SYSTEM_INFORMATION_KEYWORDS:
        return "UNKNOWN"

    return "SYSTEM_STATUS"