"""
Field parsers: turn the raw text a job site shows into structured values.

Every function takes one raw value and returns parsed values, or None/NaN
when the text gives no usable information. None of them guess: "Negotiable"
gives no salary, it does not give an average salary.
"""

from __future__ import annotations

import re

import numpy as np

from src import config

NUM = r"(\d+(?:[.,]\d+)*)\s*(k|K|lac|lakh|lacs|lakhs)?"


# ----------------------------------------------------------------- helpers --
def _clean(text) -> str:
    if text is None or (isinstance(text, float) and np.isnan(text)):
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def _to_number(num: str, unit: str | None) -> float:
    value = float(num.replace(",", ""))
    unit = (unit or "").lower()
    if unit == "k":
        value *= 1_000
    elif unit.startswith("la"):
        value *= 100_000
    return value


# ------------------------------------------------------------------ salary --
NOT_DISCLOSED = re.compile(r"negotiable|as per|company policy|not mentioned|n/?a|"
                           r"attractive|competitive|best in|depend", re.I)


def parse_salary(raw) -> dict:
    """
    'Tk. 25000 - 35000 (Monthly)'  -> min 25000, max 35000, BDT, Monthly
    'Tk 30k'                       -> min = max = 30000
    'Tk. 1.2 lac - 1.5 lac'        -> 120000 - 150000
    'USD 800 - 1200 (Monthly)'     -> USD
    'Negotiable'                   -> not disclosed
    """
    text = _clean(raw)
    out = {"Salary_Disclosed": False, "Minimum_Salary": np.nan, "Maximum_Salary": np.nan,
           "Salary_Currency": None, "Salary_Period": None}
    if not text:
        return out
    nums = [(n, u) for n, u in re.findall(NUM, text)]
    nums = [(n, u) for n, u in nums if re.search(r"\d", n)]
    if not nums:
        return out  # 'Negotiable', 'As per company policy', ...
    values = [_to_number(n, u) for n, u in nums[:2]]
    # '25 - 35k' -> both are thousands
    if len(values) == 2 and nums[1][1] and not nums[0][1] and values[0] < values[1] / 100:
        values[0] = _to_number(nums[0][0], nums[1][1])
    lo, hi = min(values), max(values)
    if lo <= 0:
        return out
    out.update(Salary_Disclosed=True, Minimum_Salary=lo, Maximum_Salary=hi)
    out["Salary_Currency"] = "USD" if re.search(r"usd|\$|dollar", text, re.I) else "BDT"
    if re.search(r"year|annual|per annum|yearly", text, re.I):
        out["Salary_Period"] = "Yearly"
    elif re.search(r"hour", text, re.I):
        out["Salary_Period"] = "Hourly"
    elif re.search(r"day|daily", text, re.I):
        out["Salary_Period"] = "Daily"
    else:
        out["Salary_Period"] = "Monthly"   # BDJobs default unit
    return out


def to_monthly_bdt(amount: float, currency: str | None, period: str | None) -> float:
    if amount is None or np.isnan(amount):
        return np.nan
    value = amount * (config.USD_TO_BDT if currency == "USD" else 1)
    if period == "Yearly":
        value /= 12
    elif period == "Hourly":
        value *= config.WORK_HOURS_PER_MONTH
    elif period == "Daily":
        value *= 22
    return round(value, 0)


# -------------------------------------------------------------- experience --
FRESHER = re.compile(r"fresher|fresh graduate|freshers? (?:are|is) (?:also )?(?:encouraged|"
                     r"welcome|eligible)|no experience|not required|0 year", re.I)


def parse_experience(raw) -> dict:
    """
    'At least 3 years' -> 3, None     '2 to 5 years' -> 2, 5
    'Up to 2 years'    -> 0, 2        'Freshers are encouraged' -> 0, None, fresher
    """
    text = _clean(raw)
    out = {"Minimum_Experience": np.nan, "Maximum_Experience": np.nan, "Fresher_Allowed": False}
    if not text:
        return out
    if FRESHER.search(text):
        out["Fresher_Allowed"] = True
    nums = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)", text)]
    nums = [n for n in nums if n <= 40]  # ignore ages, years like 2026
    if re.search(r"up ?to|maximum|max\.?|within", text, re.I) and nums:
        out["Minimum_Experience"], out["Maximum_Experience"] = 0.0, nums[0]
    elif len(nums) >= 2:
        out["Minimum_Experience"], out["Maximum_Experience"] = min(nums[:2]), max(nums[:2])
    elif len(nums) == 1:
        out["Minimum_Experience"] = nums[0]
    elif out["Fresher_Allowed"]:
        out["Minimum_Experience"] = 0.0
    if out["Minimum_Experience"] == 0:
        out["Fresher_Allowed"] = True
    return out


SENIOR_WORDS = re.compile(r"\b(senior|sr\.?|lead|head|principal|chief|manager|director|"
                          r"gm|agm|dgm|vp|architect)\b", re.I)
ENTRY_WORDS = re.compile(r"\b(intern|internship|trainee|junior|jr\.?|entry|apprentice|"
                         r"fresher|assistant)\b", re.I)


def experience_level(min_years: float, title: str, fresher: bool) -> str:
    """Years decide first; title keywords decide only when years are missing."""
    if min_years is not None and not np.isnan(min_years):
        if min_years <= config.ENTRY_MAX_YEARS:
            return "Entry"
        if min_years <= config.MID_MAX_YEARS:
            return "Mid"
        return "Senior"
    if fresher:
        return "Entry"
    title = _clean(title)
    if SENIOR_WORDS.search(title):
        return "Senior"
    if ENTRY_WORDS.search(title):
        return "Entry"
    return "Not stated"


# --------------------------------------------------------------- education --
# Rank = level of the MINIMUM qualification asked for.
EDU_LEVELS = [
    ("PhD", r"\bph\.?d\b|doctorate"),
    ("Masters", r"\bmaster|\bm\.?\s?sc\b|\bmba\b|\bmbbs\b|\bm\.?\s?a\b(?!\w)|\bmphil\b|\bmss\b|\bmcom\b"),
    ("Bachelors", r"bachelor|\bb\.?\s?sc\b|\bbba\b|\bb\.?\s?a\b(?!\w)|\bbss\b|\bbcom\b|\bb\.?com\b|"
                  r"\bbe\b|\bb\.?tech\b|\bgraduat|\bhons|honours|\bllb\b|\bbpharm|\bcse\b|\beee\b|degree"),
    ("Diploma", r"diploma"),
    ("HSC", r"\bhsc\b|higher secondary|a[- ]level"),
    ("SSC", r"\bssc\b|secondary school|o[- ]level|\bjsc\b|class (?:8|eight|10|ten)"),
]
EDU_RANK = {name: i for i, (name, _) in enumerate(reversed(EDU_LEVELS))}


def parse_education(raw) -> str | None:
    """Return the LOWEST level mentioned (that is the minimum requirement)."""
    text = _clean(raw)
    if not text:
        return None
    found = [name for name, pat in EDU_LEVELS if re.search(pat, text, re.I)]
    if not found:
        return "Other / not specific"
    return min(found, key=lambda n: EDU_RANK[n])


# --------------------------------------------------------------- work mode --
def parse_work_mode(*texts, is_remote=None) -> str:
    blob = " ".join(_clean(t) for t in texts)
    if re.search(r"hybrid", blob, re.I):
        return "Hybrid"
    if is_remote is True or re.search(r"\bremote\b|work from home|\bwfh\b|home[- ]based", blob, re.I):
        return "Remote"
    if re.search(r"work at office|on[- ]?site|in[- ]office|office based", blob, re.I):
        return "On-site"
    return "Not stated"


def parse_employment_type(*texts) -> str:
    blob = " ".join(_clean(t) for t in texts).lower()
    for label, pat in [("Internship", r"intern"), ("Part-time", r"part[- ]?time"),
                       ("Contract", r"contract|temporary|project[- ]based"),
                       ("Freelance", r"freelanc"), ("Full-time", r"full[- ]?time|permanent|fulltime")]:
        if re.search(pat, blob):
            return label
    return "Not stated"


# ---------------------------------------------------------------- location --
DIVISIONS = {
    "Dhaka": ["Dhaka", "Gazipur", "Narayanganj", "Narsingdi", "Munshiganj", "Manikganj",
              "Tangail", "Kishoreganj", "Faridpur", "Gopalganj", "Madaripur", "Rajbari",
              "Shariatpur"],
    "Chattogram": ["Chattogram", "Cox's Bazar", "Cumilla", "Feni", "Noakhali", "Lakshmipur",
                   "Chandpur", "Brahmanbaria", "Rangamati", "Khagrachhari", "Bandarban"],
    "Rajshahi": ["Rajshahi", "Bogura", "Pabna", "Sirajganj", "Natore", "Naogaon",
                 "Chapainawabganj", "Joypurhat"],
    "Khulna": ["Khulna", "Jashore", "Satkhira", "Bagerhat", "Kushtia", "Jhenaidah",
               "Magura", "Narail", "Chuadanga", "Meherpur"],
    "Barishal": ["Barishal", "Patuakhali", "Bhola", "Pirojpur", "Barguna", "Jhalokati"],
    "Sylhet": ["Sylhet", "Moulvibazar", "Habiganj", "Sunamganj"],
    "Rangpur": ["Rangpur", "Dinajpur", "Kurigram", "Gaibandha", "Nilphamari", "Lalmonirhat",
                "Thakurgaon", "Panchagarh"],
    "Mymensingh": ["Mymensingh", "Jamalpur", "Netrokona", "Sherpur"],
}
DISTRICT_TO_DIVISION = {d: div for div, ds in DIVISIONS.items() for d in ds}

# Spelling variants and well-known areas -> district
ALIASES = {
    "chittagong": "Chattogram", "ctg": "Chattogram", "comilla": "Cumilla",
    "jessore": "Jashore", "bogra": "Bogura", "barisal": "Barishal", "cox's bazar": "Cox's Bazar",
    "coxs bazar": "Cox's Bazar", "cox bazar": "Cox's Bazar", "nawabganj": "Chapainawabganj",
    "chapai nawabganj": "Chapainawabganj", "moulvi bazar": "Moulvibazar", "maulvibazar": "Moulvibazar",
    "netrakona": "Netrokona", "jhalakathi": "Jhalokati", "jhalokathi": "Jhalokati",
    "brahmanbaria": "Brahmanbaria", "khagrachari": "Khagrachhari", "laxmipur": "Lakshmipur",
    # Dhaka metro areas
    **{a: "Dhaka" for a in ["gulshan", "banani", "dhanmondi", "mirpur", "uttara", "motijheel",
                            "mohakhali", "tejgaon", "badda", "bashundhara", "baridhara",
                            "mohammadpur", "farmgate", "karwan bazar", "kawran bazar",
                            "panthapath", "niketan", "malibagh", "rampura", "khilgaon",
                            "savar", "keraniganj", "ashulia", "dohs", "paltan", "shahbag",
                            "lalbagh", "jatrabari", "nikunja", "khilkhet", "aftabnagar"]},
    "tongi": "Gazipur", "konabari": "Gazipur", "sreepur": "Gazipur", "kaliakair": "Gazipur",
    **{a: "Dhaka" for a in ["basundhara", "banasree", "shyamoli", "banglamotor", "vatara",
                            "moghbazar", "moghbazaar", "adabor", "kuril", "kakrail", "shewrapara",
                            "lalmatia", "kalabagan", "bosila", "hatirpool", "amin bazar", "pallabi",
                            "shantinagar", "sayedabad", "dhamrai", "ecb chottor", "dakshinkhan",
                            "uttarkhan", "wari", "tikatuli", "nobinagor", "nabinagar", "mohammadpur",
                            "kamrangirchar", "demra", "jurain", "postogola", "kafrul", "cantonment",
                            "agargaon", "segunbagicha", "eskaton", "bijoy nagar", "purana paltan",
                            "elephant road", "new market", "azimpur", "hazaribagh", "rayer bazar"]},
    "ukhia": "Cox's Bazar", "teknaf": "Cox's Bazar", "bhaluka": "Mymensingh", "saidpur": "Nilphamari",
    "bajitpur": "Kishoreganj", "mirsharai": "Chattogram", "mirzapur": "Tangail", "kashimpur": "Gazipur",
    "kapasia": "Gazipur", "kaliganj": "Gazipur", "singair": "Manikganj", "gazaria": "Munshiganj",
    "hatiya": "Noakhali", "sonargaon": "Narayanganj", "gangni": "Meherpur", "belabo": "Narsingdi",
    "bhairab": "Kishoreganj", "maona": "Gazipur", "hotapara": "Gazipur", "chandra": "Gazipur",
    "fatullah": "Narayanganj", "rupganj": "Narayanganj", "agrabad": "Chattogram",
    "sitakunda": "Chattogram", "patenga": "Chattogram",
}


def parse_location(raw) -> dict:
    text = _clean(raw).replace("`", "'")
    out = {"Location": None, "Division": None, "Is_Overseas": False}
    if not text or re.fullmatch(r"location not specified|n/?a", text, re.I):
        return out
    low = text.lower()
    if re.search(r"anywhere in bangladesh|all over bangladesh|any ?where", low):
        out.update(Location="Anywhere in Bangladesh", Division="Multiple")
        return out
    found = []
    for district in DISTRICT_TO_DIVISION:
        if re.search(rf"\b{re.escape(district.lower())}\b", low):
            found.append((low.find(district.lower()), district))
    for alias, district in ALIASES.items():
        if re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", low):
            found.append((low.find(alias), district))
    if found:
        district = sorted(found)[0][1]          # first mentioned place wins
        districts = {d for _, d in found}
        out["Location"] = district
        out["Division"] = (DISTRICT_TO_DIVISION[district]
                           if len({DISTRICT_TO_DIVISION[d] for d in districts}) == 1 else "Multiple")
        return out
    if re.search(r"saudi|qatar|uae|dubai|oman|kuwait|malaysia|singapore|bahrain|turkey|poland|"
                 r"japan|korea|romania|maldives|croatia|serbia|abroad|overseas", low):
        out.update(Location="Overseas", Division="Overseas", Is_Overseas=True)
        return out
    out["Location"] = "Other / unclear"
    return out
