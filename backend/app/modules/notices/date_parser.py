"""Bikram Sambat (BS) <-> Anno Domini (AD) Date Parsing & Conversion Helper.

Handles:
- Parsing strings in BS format (e.g. '2081/01/15', '२०८१-०१-१५', '२०८१ वैशाख १५', '2081-1-15')
- Parsing strings in AD format (e.g. '2024-04-27', '2024/04/27')
- Bidirectional conversion between BS and AD dates using nepali_datetime
- Range and validity checks (e.g. valid month 1-12, valid days per BS calendar)
"""

import re
from datetime import date, datetime
from typing import Optional, Tuple
import nepali_datetime

from backend.app.modules.notices.normalization import nepali_to_latin_digits

# Month name mapping in Nepali
NEPALI_MONTH_NAMES = {
    "बैशाख": 1,
    "वैशाख": 1,
    "जेठ": 2,
    "ज्येष्ठ": 2,
    "असार": 3,
    "आषाढ": 3,
    "साउन": 4,
    "श्रावण": 4,
    "भदौ": 5,
    "भाद्र": 5,
    "असोज": 6,
    "आश्विन": 6,
    "कार्तिक": 7,
    "कात्तिक": 7,
    "मंसिर": 8,
    "मङ्सिर": 8,
    "मार्ग": 8,
    "पुस": 9,
    "पौष": 9,
    "माघ": 10,
    "फागुन": 11,
    "फाल्गुन": 11,
    "चैत": 12,
    "चैत्र": 12,
}


def parse_bs_date(date_str: str) -> Optional[nepali_datetime.date]:
    """Parse a string into a nepali_datetime.date object.
    
    Accepts:
    - '२०८१-०१-१५' or '2081-01-15'
    - '२०८१/०१/१५' or '2081/01/15'
    - '२०८१.०१.१५' or '2081.01.15'
    - '२०८१ वैशाख १५' or '2081 Baishakh 15'
    """
    if not date_str:
        return None

    cleaned = nepali_to_latin_digits(date_str.strip())

    # Try numeric YYYY-MM-DD or YYYY/MM/DD or YYYY.MM.DD
    num_match = re.search(r"(\b20[0-9]{2})[-/.](0?[1-9]|1[0-2])[-/.](0?[1-9]|[12][0-9]|3[0-2])\b", cleaned)
    if num_match:
        year = int(num_match.group(1))
        month = int(num_match.group(2))
        day = int(num_match.group(3))
        try:
            return nepali_datetime.date(year, month, day)
        except Exception:
            return None

    # Try named month format: YYYY [Month] DD or DD [Month] YYYY
    for month_name, m_num in NEPALI_MONTH_NAMES.items():
        if month_name in date_str:
            # Pattern: 2081 वैशाख 15
            match = re.search(r"(\b20[0-9]{2})\s+" + re.escape(month_name) + r"\s+(\d{1,2})", cleaned)
            if match:
                y = int(match.group(1))
                d = int(match.group(2))
                try:
                    return nepali_datetime.date(y, m_num, d)
                except Exception:
                    return None
            # Pattern: 15 वैशाख 2081
            match2 = re.search(r"(\d{1,2})\s+" + re.escape(month_name) + r"\s+(\b20[0-9]{2})", cleaned)
            if match2:
                d = int(match2.group(1))
                y = int(match2.group(2))
                try:
                    return nepali_datetime.date(y, m_num, d)
                except Exception:
                    return None

    return None


def parse_ad_date(date_str: str) -> Optional[date]:
    """Parse a string into an AD datetime.date object."""
    if not date_str:
        return None

    cleaned = nepali_to_latin_digits(date_str.strip())
    match = re.search(r"(\b19[0-9]{2}|20[0-9]{2})[-/.](0?[1-9]|1[0-2])[-/.](0?[1-9]|[12][0-9]|3[01])\b", cleaned)
    if match:
        year = int(match.group(1))
        month = int(match.group(2))
        day = int(match.group(3))
        try:
            return date(year, month, day)
        except Exception:
            return None
    return None


def bs_to_ad(bs_date_or_str: nepali_datetime.date | str) -> Optional[date]:
    """Convert BS date (string or nepali_datetime.date) to AD date."""
    if isinstance(bs_date_or_str, str):
        bs_date = parse_bs_date(bs_date_or_str)
    else:
        bs_date = bs_date_or_str

    if not bs_date:
        return None

    try:
        return bs_date.to_datetime_date()
    except Exception:
        return None


def ad_to_bs(ad_date_or_str: date | datetime | str) -> Optional[nepali_datetime.date]:
    """Convert AD date (string or datetime/date) to BS date."""
    if isinstance(ad_date_or_str, str):
        ad_date = parse_ad_date(ad_date_or_str)
    elif isinstance(ad_date_or_str, datetime):
        ad_date = ad_date_or_str.date()
    else:
        ad_date = ad_date_or_str

    if not ad_date:
        return None

    try:
        return nepali_datetime.date.from_datetime_date(ad_date)
    except Exception:
        return None


def normalize_date_pair(
    date_bs_str: Optional[str] = None,
    date_ad_val: Optional[date | datetime | str] = None,
) -> Tuple[Optional[str], Optional[date], Optional[str]]:
    """Harmonize BS and AD dates.
    
    If one is missing, derives it from the other.
    If both are provided, validates that they correspond to the same day.
    
    Returns:
        (canonical_bs_str, canonical_ad_date, warning_message)
    """
    bs_obj = parse_bs_date(date_bs_str) if date_bs_str else None

    ad_obj = None
    if isinstance(date_ad_val, (date, datetime)):
        ad_obj = date_ad_val.date() if isinstance(date_ad_val, datetime) else date_ad_val
    elif isinstance(date_ad_val, str) and date_ad_val:
        ad_obj = parse_ad_date(date_ad_val)

    if not bs_obj and not ad_obj:
        return (None, None, "No date detected or provided")

    warning = None

    if bs_obj and not ad_obj:
        ad_obj = bs_to_ad(bs_obj)
    elif ad_obj and not bs_obj:
        bs_obj = ad_to_bs(ad_obj)
    elif bs_obj and ad_obj:
        # Both provided: verify concordance
        derived_ad = bs_to_ad(bs_obj)
        if derived_ad and derived_ad != ad_obj:
            warning = f"BS date '{bs_obj.strftime('%Y-%m-%d')}' resolves to AD '{derived_ad}' but AD '{ad_obj}' was provided"

    bs_str = bs_obj.strftime("%Y-%m-%d") if bs_obj else None
    return (bs_str, ad_obj, warning)
