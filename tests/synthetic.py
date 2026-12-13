"""
SYNTHETIC rows for testing the pipeline ONLY.

These imitate the *format* of JobSpy/BDJobs output (salary strings, experience
phrasing, locations) so the code can be exercised offline. They are not job
postings and must never be analysed, published, or mixed into data/.
"""

import random

import pandas as pd

TITLES = ["Data Analyst", "Junior Data Analyst", "Data Scientist", "Software Engineer (PHP/Laravel)",
          "Senior Software Engineer", "Frontend Developer (React)", "Accounts Officer", "Sales Executive",
          "Merchandiser", "Lecturer, CSE", "Medical Officer", "Civil Engineer", "HR Executive",
          "Business Intelligence Analyst", "Flutter Developer", "IT Support Engineer", "Driver",
          "Digital Marketing Executive", "QA Engineer", "Assistant Manager, Supply Chain"]
CATS = ["IT & Telecommunication", "Accounting/Finance", "Garments/Textile", "Bank/ Non-Bank Fin. Institution",
        "Education/Training", "Medical/Pharma", "Engineer/Architects", "Marketing/Sales", None]
LOCS = ["Dhaka", "Dhaka (Gulshan)", "Chattogram", "Gazipur", "Narayanganj", "Sylhet", "Anywhere in Bangladesh",
        "Khulna", "Rajshahi", "Dhaka, Chittagong", "Saudi Arabia", None]
EXPS = ["At least 1 year", "2 to 4 years", "At least 5 years", "Freshers are encouraged to apply",
        "3 to 6 years", "Up to 2 years", None]
SKILL_SNIPPETS = ["Python, SQL and Power BI", "Excel (pivot, VLOOKUP)", "PHP, Laravel, MySQL, Git",
                  "React, JavaScript, HTML/CSS", "Tally and ERP", "Flutter, Dart, REST API",
                  "Machine learning with Python, Pandas, NumPy", "Tableau is an added advantage",
                  "AWS and Docker experience is a plus", "Good English communication skills"]
EDU = ["Bachelor of Science (BSc) in CSE", "MBA in Finance", "HSC", "Diploma in Engineering",
       "Masters in any discipline", None]


def make_raw(n: int = 400, seed: int = 7) -> pd.DataFrame:
    rnd = random.Random(seed)
    rows = []
    for i in range(n):
        lo = rnd.choice([None, None, 15000, 25000, 40000, 60000, 90000, 150000])
        hi = lo * rnd.choice([1, 1.3, 1.5]) if lo else None
        text = (f"Requirements: {rnd.choice(EDU) or ''}. Skills: {rnd.choice(SKILL_SNIPPETS)}. "
                f"{rnd.choice(SKILL_SNIPPETS)}. {rnd.choice(['Work from home', 'Hybrid', 'Work at office', ''])}")
        rows.append({
            "id": f"bd-{1500000 + i}", "job_url": f"https://bdjobs.com/h/details/{1500000 + i}",
            "title": rnd.choice(TITLES), "company": rnd.choice(["Alpha Ltd", "Beta Bank PLC", "Gamma Textiles",
                                                                  "Delta Soft", "Confidential", "Epsilon Pharma"]),
            "location": rnd.choice(LOCS), "date_posted": "2026-11-20", "job_type": rnd.choice(["fulltime", "parttime", "contract", None]),
            "min_amount": lo, "max_amount": hi, "currency": "BDT", "interval": "monthly" if lo else None,
            "is_remote": False, "description": text, "job_function": rnd.choice(CATS),
            "experience_range": rnd.choice(EXPS), "vacancy_count": rnd.choice([1, 2, 5, None]),
            "emails": "someone@example.com",
        })
    rows += [dict(rows[0], id="bd-1999999", job_url="https://bdjobs.com/h/details/1999999")]  # dup content
    return pd.DataFrame(rows)
