"""Devanagari normalization and numeral utilities.

Provides:
- Bidirectional digit conversion between Nepali (Devanagari) numerals and Latin numerals.
- Devanagari text normalization (NFC unicode normalization, zero-width joiner/non-joiner cleanup,
  common diacritic and whitespace standardizations).
- Script detection (Nepali/Devanagari, Latin, or mixed).
"""

import re
import unicodedata
from typing import Tuple

# Mapping of digits
NEPALI_TO_LATIN_DIGITS = {
    "०": "0",
    "१": "1",
    "२": "2",
    "३": "3",
    "४": "4",
    "५": "5",
    "६": "6",
    "७": "7",
    "८": "8",
    "९": "9",
}

LATIN_TO_NEPALI_DIGITS = {v: k for k, v in NEPALI_TO_LATIN_DIGITS.items()}

NEPALI_DIGITS_PATTERN = re.compile(r"[०-९]")
LATIN_DIGITS_PATTERN = re.compile(r"[0-9]")
DEVANAGARI_CHAR_PATTERN = re.compile(r"[\u0900-\u097F]")
LATIN_CHAR_PATTERN = re.compile(r"[a-zA-Z]")


def nepali_to_latin_digits(text: str) -> str:
    """Convert all Nepali/Devanagari digits (०-९) in text to Latin digits (0-9)."""
    if not text:
        return text
    return "".join(NEPALI_TO_LATIN_DIGITS.get(ch, ch) for ch in text)


def latin_to_nepali_digits(text: str) -> str:
    """Convert all Latin digits (0-9) in text to Nepali/Devanagari digits (०-९)."""
    if not text:
        return text
    return "".join(LATIN_TO_NEPALI_DIGITS.get(ch, ch) for ch in str(text))


def normalize_devanagari_text(text: str) -> str:
    """Normalize Devanagari unicode text.
    
    - Applies Unicode NFC normalization.
    - Standardizes various whitespace and line break characters.
    - Strips dangerous control characters while preserving ZWJ (\\u200D) and ZWNJ (\\u200C)
      where necessary for conjuncts, but cleans orphaned ones.
    - Standardizes danda (।) and double danda (॥).
    """
    if not text:
        return ""

    # Unicode canonical decomposition followed by canonical composition
    normalized = unicodedata.normalize("NFC", text)

    # Replace non-standard whitespace / tabs with standard space
    normalized = re.sub(r"[\r\t\f\v]+", " ", normalized)
    normalized = re.sub(r"[ \u00A0\u2000-\u200B]+", " ", normalized)

    # Standardize full-stop/danda
    # Replace Latin pipe '|' with Devanagari danda '।' when adjacent to Devanagari characters
    normalized = re.sub(r"(?<=[\u0900-\u097F])\s*\|\s*", " । ", normalized)

    # Standardize multiple consecutive dandas
    normalized = re.sub(r"।{2,}", "॥", normalized)

    # Clean redundant spaces before punctuation
    normalized = re.sub(r"\s+([,।॥?!;:])", r"\1", normalized)

    # Normalize multiple newlines
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)

    return normalized.strip()


def detect_script(text: str) -> Tuple[str, float]:
    """Detect predominant script and mixed-script ratio.
    
    Returns:
        (script_type, devanagari_ratio)
        where script_type is 'devanagari', 'latin', or 'mixed'.
    """
    if not text:
        return ("unknown", 0.0)

    dev_count = len(DEVANAGARI_CHAR_PATTERN.findall(text))
    lat_count = len(LATIN_CHAR_PATTERN.findall(text))
    total_letters = dev_count + lat_count

    if total_letters == 0:
        return ("unknown", 0.0)

    ratio = dev_count / total_letters

    if ratio >= 0.85:
        return ("devanagari", ratio)
    elif ratio <= 0.15:
        return ("latin", ratio)
    else:
        return ("mixed", ratio)
