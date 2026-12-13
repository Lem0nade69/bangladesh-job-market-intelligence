"""
Rule-based taxonomies: job-title families, industries, and skills.

Rules are deliberately simple and readable so every classification can be
explained in an interview. Order matters: the first matching rule wins, so
specific patterns come before general ones.
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------- titles --
# (standard title, regex on the job title, is_it_role)
TITLE_RULES: list[tuple[str, str, bool]] = [
    ("Data Scientist",            r"data scien|machine learning|\bml\b|\bai\b engineer|ai/ml|deep learning|nlp", True),
    ("Data Engineer",             r"data engineer|etl|big data|data warehouse", True),
    ("Data Analyst",              r"data analy|analytics|\bmis\b|data management|data entry analyst", True),
    ("Business Intelligence",     r"\bbi\b|business intelligence|power ?bi|tableau|reporting analyst", True),
    ("DevOps / Cloud Engineer",   r"devops|cloud|\bsre\b|site reliability|kubernetes|aws engineer", True),
    ("QA / Test Engineer",        r"\bqa\b|\bsqa\b|quality assurance.*(software|engineer)|test(ing)? engineer|tester", True),
    ("Full Stack Developer",      r"full[- ]?stack|mern|mean stack", True),
    ("Mobile Developer",          r"android|\bios\b|flutter|react native|mobile (app|application)", True),
    ("Frontend Developer",        r"front[- ]?end|react(\.?js)?|angular|vue|ui developer", True),
    ("Backend Developer",         r"back[- ]?end|laravel|django|node(\.?js)?|\.net|asp\.net|spring|golang", True),
    ("UI/UX Designer",            r"ui/?ux|ux|product designer", True),
    ("Software Engineer",         r"software|programmer|developer|web dev|php|python|java\b|sw engineer", True),
    ("Network / System Admin",    r"network|system admin|sysadmin|server|noc|infrastructure", True),
    ("Cybersecurity",             r"security analyst|cyber|information security|soc analyst|penetration", True),
    ("IT Support",                r"it support|it officer|it executive|hardware|help ?desk|technical support|it assistant", True),
    ("Product / Project Manager (IT)", r"(product|project) (manager|owner).*(software|it|digital)|scrum|product owner", True),
    ("Graphic Designer",          r"graphic|motion|video edit|visualiz|গ্রাফিক্স", False),
    ("Digital Marketing",         r"digital marketing|seo|social media|content (writer|creator)|performance market", False),
    ("Accounts / Finance",        r"account|finance|audit|tax|treasury|credit|\bvat\b|cashier|হিসাব|একাউন্ট|অ্যাকাউন্ট|ক্যাশিয়ার|অডিট", False),
    ("Sales",                     r"sales|business development|territory|\bkam\b|key account|relationship officer|বিক্রয়|সেলস|বিক্রি", False),
    ("Marketing",                 r"marketing|brand|communication|\bpr\b|মার্কেটিং", False),
    ("Office Assistant / Peon",   r"office (assistant|attendant|boy)|peon|\bmlss\b|অফিস সহকারী|অফিস সহায়ক|পিয়ন|পিওন", False),
    ("Computer / Data Entry Operator", r"computer operator|data entry|typist|কম্পিউটার অপারেটর|ডাটা এন্ট্রি", False),
    ("HR / Admin",                r"\bhr\b|human resource|admin|recruit|talent|payroll|office (assistant|executive)", False),
    ("Customer Service",          r"customer (service|care|support)|call cent|front desk|receptionist", False),
    ("Supply Chain / Procurement", r"supply chain|procure|purchase|logistic|store|inventory|warehouse|commercial", False),
    ("Merchandiser (RMG)",        r"merchandis", False),
    ("Production / Quality (Mfg)", r"production|quality (control|assurance)|\bqc\b|factory|plant|compliance", False),
    ("Civil Engineer",            r"civil|structural|site engineer|quantity survey", False),
    ("Electrical / Electronics Engineer", r"electrical (engineer|engineering)|electronics? engineer|\beee\b|engineer.*(electric|power)|substation", False),
    ("Mechanical Engineer",       r"mechanical (engineer|engineering)|engineer.*mechanical|hvac|maintenance engineer|automobile engineer", False),
    ("Teacher / Education",       r"teacher|lecturer|instructor|tutor|professor|faculty|coordinator.*school|principal|শিক্ষক|প্রভাষক|প্রশিক্ষক|ইন্সট্রাক্টর|অধ্যক্ষ", False),
    ("Doctor / Medical",          r"doctor|physician|medical officer|consultant.*(medicine|surgery)|dentist|mbbs|ডাক্তার|চিকিৎসক", False),
    ("Nurse / Health",            r"nurse|pharmacist|lab tech|medical technolog|physiotherap|paramedic|health|caregiver|নার্স|প্যারামেডিক|টেকনোলজিস্ট|কেয়ার গিভার", False),
    ("Driver / Transport",        r"driver|transport|delivery|rider|ড্রাইভার|চালক|ডেলিভারি", False),
    ("Security / Guard",          r"security guard|guard|security officer|security|watchman|সিকিউরিটি|নিরাপত্তা|প্রহরী|গার্ড", False),
    ("Chef / Restaurant Staff",   r"chef|cook|commis|waiter|waitress|barista|kitchen|restaurant|শেফ|কুক|বাবুর্চি|ওয়েটার|হোটেল বয়", False),
    ("Cleaner / Housekeeping",    r"cleaner|housekeep|caretaker|laundry|ward boy|আয়া|ক্লিনার|কেয়ারটেকার|লন্ড্রি|ওয়ার্ড বয়", False),
    ("Technician / Machine Operator", r"technician|operator|welder|machine|mechanic|electrician|fitter|carpenter|টেকনিশিয়ান|ইলেকট্রিশিয়ান|ওয়েল্ডার|অপারেটর|মেকানিক|কার্পেন্টার|মিস্ত্রি", False),
    ("Labour / General Worker",   r"\blabou?r\b|worker|mason|helper|লেবার|শ্রমিক|ওয়ার্কার|হেল্পার", False),
    ("Personal Assistant / Receptionist", r"personal assistant|\bpa\b|receptionist|front desk|secretary|\bps\b|রিসিপশনিস্ট", False),
    ("Executive / Officer (General)", r"executive|officer|assistant|associate|coordinator", False),
    ("Manager (General)",         r"manager|head|director|\bgm\b|\bagm\b|\bdgm\b|ব্যবস্থাপক|ম্যানেজার", False),
]
_TITLE_RX = [(name, re.compile(p, re.I), it) for name, p, it in TITLE_RULES]


def standardise_title(title: str) -> tuple[str, bool]:
    title = title or ""
    for name, rx, is_it in _TITLE_RX:
        if rx.search(title):
            return name, is_it
    return "Other", False


# ---------------------------------------------------------------- industry --
# Applied to the site's own category/industry text first, then to the
# company name, then to the standard title family.
INDUSTRY_RULES: list[tuple[str, str]] = [
    # Order matters: specific sectors first, broad words ("industries", "group") last.
    ("Garments & Textile (RMG)",   r"garment|textile|apparel|knit|denim|sweater|\brmg\b|spinning|fashion|dyeing|composite|washing"),
    ("Hospitality & Travel",       r"hotel|restaurant|resort|travel|\btours?\b|airline|aviation|hospitality|\bcafe\b|kitchen|food court"),
    ("Pharmaceuticals & Healthcare", r"pharma|hospital(?!ity)|clinic|health|medical|diagnostic|\beye\b|dental|physio|nursing"),
    ("Banking & Financial Services", r"bank|insurance|leasing|microfinance|\bmfi\b|investment|securities|capital|finance (ltd|limited|plc)"),
    ("Overseas & HR Services",     r"overseas|recruiting|manpower|\bhr (solutions?|services?)\b|staffing|outsourcing"),
    ("IT & Software",              r"software|telecom|information technology|\bict\b|\bit (ltd|limited|solutions?)\b|"
                                   r"technologies|e-?commerce|\bsoft\b|computer|\bdigital\b(?! hospital)|\bweb\b|\bapps?\b"),
    ("Education",                  r"school|college|university|education|academy|coaching|institute|polytechnic|madrasa|tutor|kindergarten"),
    ("NGO & Development",          r"\bngo\b|foundation|charity|unicef|undp|brac|humanitarian|non-?profit|society|association|"
                                   r"shushilan|\bsamity\b|council for|development (organi[sz]ation|centre|center)"),
    ("Engineering & Construction", r"construction|real estate|engineering|architect|builders|property|properties|housing|developments?\b"),
    ("Logistics & Supply Chain",   r"logistic|shipping|freight|courier|supply chain|transport|express"),
    ("Media, Advertising & Marketing", r"media|advertis|marketing|agency|creative|news|publication|event|studio|production house"),
    ("Energy & Power",             r"power|energy|solar|\boil\b|\bgas\b|petroleum|\blpg\b"),
    ("Government & Public Sector", r"government|ministry|directorate|bangladesh (army|navy|air force)|public sector|authority|city corporation"),
    ("Sales & Distribution",       r"distribut|retail|trading|super ?shop|wholesale|\bmart\b|\bshop\b|showroom|traders|\bstore\b|plaza"),
    ("Manufacturing & FMCG",       r"manufactur|fmcg|consumer|food|beverage|plastic|steel|cement|chemical|industr|factory|mills?\b|"
                                   r"agro|feed|motors|automobile|paper|packag|ceramic|tannery|leather|electronics|hi-tech"),
]
# Source categories that imply an industry (functional ones such as Accounting/Finance do not)
CATEGORY_TO_INDUSTRY = {
    "Garments/Textile": "Garments & Textile (RMG)", "Garments/Machine Technician": "Garments & Textile (RMG)",
    "Sewing Operator": "Garments & Textile (RMG)",
    "Healthcare/Medical": "Pharmaceuticals & Healthcare", "Pharmaceutical": "Pharmaceuticals & Healthcare",
    "Nurse": "Pharmaceuticals & Healthcare", "Medical Technologist": "Pharmaceuticals & Healthcare",
    "Physiotherapist": "Pharmaceuticals & Healthcare",
    "Education/Training": "Education", "Bank/Non-Bank Fin. Institution": "Banking & Financial Services",
    "NGO/Development": "NGO & Development", "IT/Telecommunication": "IT & Software",
    "Hospitality/Travel/Tourism": "Hospitality & Travel", "Chef/Cook": "Hospitality & Travel",
    "Waiter/Restaurant Staff": "Hospitality & Travel", "Agro (Plant/Animal/Fisheries)": "Manufacturing & FMCG",
    "Overseas jobs": "Overseas & HR Services",
}
_INDUSTRY_RX = [(name, re.compile(p, re.I)) for name, p in INDUSTRY_RULES]

TITLE_TO_INDUSTRY = {
    "Accounts / Finance": "Banking & Financial Services",
    "Merchandiser (RMG)": "Garments & Textile (RMG)",
    "Teacher / Education": "Education",
    "Doctor / Medical": "Pharmaceuticals & Healthcare",
    "Nurse / Health": "Pharmaceuticals & Healthcare",
    "Civil Engineer": "Engineering & Construction",
}


def classify_industry(category: str, company: str, title_std: str, is_it: bool) -> tuple[str, str]:
    """Return (industry, basis). Company name first: a category such as
    'Accounting/Finance' is a job FUNCTION, not the employer's industry."""
    if company:
        for name, rx in _INDUSTRY_RX:
            if rx.search(company):
                return name, "company_name"
    if category in CATEGORY_TO_INDUSTRY:
        return CATEGORY_TO_INDUSTRY[category], "site_category"
    if title_std in TITLE_TO_INDUSTRY:
        return TITLE_TO_INDUSTRY[title_std], "title_family"
    if is_it:
        return "IT & Software", "title_family"
    return "Unclassified", "none"


# ------------------------------------------------------------------ skills --
# canonical -> (type, regex). Case-insensitive unless the pattern starts with (?-i).
SKILLS: dict[str, tuple[str, str]] = {
    # Programming languages
    "Python":      ("language", r"\bpython\b"),
    "Java":        ("language", r"\bjava\b(?!\s*script)"),
    "JavaScript":  ("language", r"\bjavascript\b|\bjs\b|\bes6\b"),
    "TypeScript":  ("language", r"\btypescript\b"),
    "PHP":         ("language", r"\bphp\b"),
    "C#":          ("language", r"\bc#|c sharp\b"),
    "C++":         ("language", r"\bc\+\+"),
    "C":           ("language", r"(?-i:(?<![\w+#.])C(?=\s*(?:,|/|programming|language|\+\+\s*,)))"),
    "Go":          ("language", r"\bgolang\b|\bgo (?:language|lang)\b"),
    "Kotlin":      ("language", r"\bkotlin\b"),
    "Swift":       ("language", r"\bswift\b"),
    "Dart":        ("language", r"\bdart\b"),
    "Ruby":        ("language", r"\bruby\b"),
    "R":           ("language", r"(?-i:(?<![\w.])R(?=\s*(?:,|/|\)|programming|language|studio|\band\b)))"),
    "SQL":         ("language", r"\bsql\b|\bt-sql\b|\bpl/sql\b"),
    "Scala":       ("language", r"\bscala\b"),
    "Rust":        ("language", r"\brust\b"),
    # Data & analytics
    "Excel":            ("data", r"\bexcel\b|spreadsheet|ms office|microsoft office"),
    "Advanced Excel":   ("data", r"advanced excel|pivot|vlookup|xlookup|power query"),
    "Power BI":         ("data", r"power ?bi"),
    "Tableau":          ("data", r"\btableau\b"),
    "Looker / Data Studio": ("data", r"looker|data studio"),
    "Pandas":           ("data", r"\bpandas\b"),
    "NumPy":            ("data", r"\bnumpy\b"),
    "Statistics":       ("data", r"statistical (analysis|tool|software|model|method)|\bspss\b|\bstata\b|\beviews\b"),
    "Machine Learning": ("data", r"machine learning|\bml (engineer|model)"),
    "Deep Learning":    ("data", r"deep learning|tensorflow|pytorch|keras"),
    "NLP":              ("data", r"\bnlp\b|natural language"),
    "Data Visualization": ("data", r"data visuali[sz]ation|dashboard"),
    "ETL":              ("data", r"\betl\b|data pipeline"),
    "Spark":            ("data", r"\bspark\b|pyspark|hadoop"),
    "Generative AI / LLM": ("data", r"large language model|generative ai|\bgen ?ai\b|chatgpt|prompt engineering|langchain"),
    # Databases
    "MySQL":       ("database", r"\bmysql\b"),
    "PostgreSQL":  ("database", r"postgres"),
    "Oracle":      ("database", r"\boracle\b"),
    "SQL Server":  ("database", r"sql server|mssql"),
    "MongoDB":     ("database", r"mongo"),
    "Redis":       ("database", r"\bredis\b"),
    # Web & frameworks
    "React":       ("framework", r"\breact(\.?js)?\b(?! native)"),
    "Angular":     ("framework", r"\bangular"),
    "Vue":         ("framework", r"\bvue"),
    "Next.js":     ("framework", r"next\.?js"),
    "Node.js":     ("framework", r"node\.?js|\bnode\b|express\.?js"),
    "Laravel":     ("framework", r"laravel"),
    "Django":      ("framework", r"django"),
    "Flask / FastAPI": ("framework", r"\bflask\b|fastapi"),
    "Spring Boot": ("framework", r"spring"),
    ".NET":        ("framework", r"\.net\b|asp\.net"),
    "Flutter":     ("framework", r"flutter"),
    "React Native": ("framework", r"react native"),
    "HTML/CSS":    ("framework", r"\bhtml|\bcss|tailwind|bootstrap"),
    "REST API":    ("framework", r"rest(ful)? api|\bapi\b"),
    "WordPress":   ("framework", r"wordpress"),
    # Cloud & tools
    "AWS":         ("cloud_devops", r"\baws\b|amazon web services"),
    "Azure":       ("cloud_devops", r"\bazure\b"),
    "GCP":         ("cloud_devops", r"\bgcp\b|google cloud"),
    "Docker":      ("cloud_devops", r"docker"),
    "Kubernetes":  ("cloud_devops", r"kubernetes|\bk8s\b"),
    "Linux":       ("cloud_devops", r"linux|ubuntu|centos"),
    "Git":         ("cloud_devops", r"\bgit\b|github|gitlab"),
    "CI/CD":       ("cloud_devops", r"ci/cd|jenkins|github actions"),
    "Networking (CCNA etc.)": ("cloud_devops", r"ccna|ccnp|mikrotik|networking|tcp/ip|lan/wan"),
    # Business software
    "ERP / SAP":   ("business_tool", r"\berp\b|\bsap\b|oracle ebs|odoo|tally"),
    "Accounting software": ("business_tool", r"tally|quickbooks|xero|peachtree"),
    "AutoCAD":     ("business_tool", r"autocad|revit|etabs|staad"),
    "Adobe Creative Suite": ("business_tool", r"photoshop|illustrator|premiere|after effects|adobe"),
    "Figma":       ("business_tool", r"figma|adobe xd|sketch\b"),
    "Digital marketing tools": ("business_tool", r"\bseo\b|google ads|facebook ads|meta ads|google analytics"),
    # Soft / general
    "English communication": ("soft", r"(english|communication) (communication|proficiency|fluency|speaking|writing|skill)|"
                                      r"fluent in english|proficien\w* in english|good (command|knowledge) (of|in) english|"
                                      r"written and verbal|verbal and written|spoken english"),
    "Bangla communication":  ("soft", r"\bbangla (typing|writing|communication|proficiency)|bengali (typing|writing)|bijoy|avro"),
    "Teamwork":              ("soft", r"team ?work|team player"),
    "Problem solving":       ("soft", r"problem[- ]solving|analytical (skill|thinking|mind)"),
    "Leadership":            ("soft", r"leadership|lead a team|team management"),
    "Time management":       ("soft", r"time management|meet deadlines|work under pressure"),
    "Negotiation":           ("soft", r"negotiat"),
    "Presentation":          ("soft", r"presentation skill"),
    "Driving licence":       ("soft", r"driving licen[cs]e"),
}


def _compile(pattern: str) -> re.Pattern:
    return re.compile(pattern) if pattern.startswith("(?-i") else re.compile(pattern, re.I)


_SKILL_RX = {name: (stype, _compile(p)) for name, (stype, p) in SKILLS.items()}
SKILL_TYPE = {name: stype for name, (stype, _) in SKILLS.items()}
LANGUAGES = [n for n, t in SKILL_TYPE.items() if t == "language"]


def extract_skills(*texts) -> list[str]:
    blob = " \n ".join(t for t in texts if isinstance(t, str) and t)
    if not blob:
        return []
    found = [name for name, (_, rx) in _SKILL_RX.items() if rx.search(blob)]
    # 'Advanced Excel' implies Excel; keep both. 'React Native' should not count as React.
    if "React Native" in found and "React" in found and not re.search(r"\breact(\.?js)?\b(?! native)", blob, re.I):
        found.remove("React")
    return sorted(found)


# -------------------------------------------------------- fields of study --
# Discipline named in the education requirement. Order = display order.
DISCIPLINES: dict[str, str] = {
    "CSE / Computer Science / IT": r"\bcse\b|computer science|computer engineering|\bict\b|information technology|software engineering|\bbcs\b",
    "EEE / Electrical & Electronics": r"\beee\b|electrical|electronics|\bete\b",
    "Civil Engineering":            r"civil",
    "Mechanical Engineering":       r"mechanical|\bme\b",
    "Textile Engineering":          r"textile|apparel|fashion design|wet process|yarn|fabric",
    "Architecture":                 r"architect|\bb\.?arch",
    "Business (BBA/MBA)":           r"\bbba\b|\bmba\b|business admin|business studies|\bbbs\b|\bmbs\b|commerce|\bbcom|\bmcom",
    "Accounting / Finance":         r"accounting|finance|\bca\b|\bacca\b|\bcma\b|chartered",
    "Marketing":                    r"marketing",
    "Management / HRM":             r"management|human resource|\bhrm\b",
    "Economics":                    r"economics",
    "Statistics / Mathematics":     r"statistic|mathematic|applied math",
    "Medicine (MBBS / BDS)":        r"\bmbbs\b|\bbds\b|medicine|\bfcps\b|\bmd\b|\bms\b in",
    "Pharmacy":                     r"pharmac|\bb\.?pharm|\bm\.?pharm",
    "Nursing / Health sciences":    r"nursing|midwifery|public health|physiotherap|medical technolog|paramedic|\bdmf\b",
    "Agriculture / Fisheries":      r"agricultur|fisheries|veterinar|\bdvm\b|animal husbandry|agronom|forestry",
    "English / Humanities":         r"english|bangla|literature|journalism|mass communication|social science|sociology|anthropology",
    "Law (LLB)":                    r"\bllb\b|\bllm\b|\blaw\b",
    "Hospitality / Tourism":        r"hospitality|tourism|hotel management|culinary",
}
_DISC_RX = {k: re.compile(v, re.I) for k, v in DISCIPLINES.items()}


def extract_disciplines(text: str) -> list[str]:
    if not isinstance(text, str) or not text:
        return []
    return [k for k, rx in _DISC_RX.items() if rx.search(text)]
