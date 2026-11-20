"""Arabic text normalisation for matching keys.

Display names are never changed (only outer whitespace is trimmed); these
functions produce separate keys used to match the same place across rows and
files despite spelling variants.
"""
import re
import unicodedata

# Harakat, Quranic marks and superscript alef
_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭ]")
_TATWEEL = "ـ"
_CHAR_MAP = str.maketrans(
    {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
        "ة": "ه",
        **{chr(0x0660 + i): str(i) for i in range(10)},  # Arabic-Indic digits
        **{chr(0x06F0 + i): str(i) for i in range(10)},  # Extended (Persian) digits
    }
)
_SLASH_SPACES = re.compile(r"\s*/\s*")
_SPACES = re.compile(r"\s+")
_DISTRICT_PREFIX = re.compile(r"^حي\s+")  # "حي الشلال" -> "الشلال" (applied after ى->ي)


def normalize_arabic(text: str | None) -> str:
    """Return a matching key: unify letter variants, drop diacritics/tatweel,
    tidy whitespace. Hamza on waw/yaa (ؤ, ئ) is left alone on purpose."""
    if text is None:
        return ""
    t = unicodedata.normalize("NFKC", str(text))
    t = _DIACRITICS.sub("", t).replace(_TATWEEL, "")
    t = t.translate(_CHAR_MAP)
    t = _SLASH_SPACES.sub("/", t)
    return _SPACES.sub(" ", t).strip()


def district_key(name: str | None) -> str:
    """Matching key for a district name; also drops a leading "حي"/"حى" prefix."""
    key = normalize_arabic(name)
    stripped = _DISTRICT_PREFIX.sub("", key)
    return stripped or key


def split_city_district(value: str | None) -> tuple[str, str]:
    """Split the MOJ "city/district" field at the first slash.

    Returns (city_part, district_part) with outer whitespace trimmed. A value
    without a slash is treated as a district with no city part.
    """
    text = "" if value is None else str(value)
    if "/" not in text:
        return "", text.strip()
    city, district = text.split("/", 1)
    return city.strip(), district.strip()
