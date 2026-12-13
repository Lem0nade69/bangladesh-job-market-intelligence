# LinkedIn post (ready to paste)

Attach 4 images: `visuals/01b_jobs_by_category.png`, `visuals/05_salary_by_experience.png`, `visuals/02b_fields_of_study.png`, and a Power BI dashboard screenshot (or `visuals/10_entry_level_opportunities.png`).

---

**What does Bangladesh's job market actually ask for? I analysed 5,205 BDJobs postings to find out.**

Using a snapshot of job ads live in June 2026, I built an end-to-end analytics project: data audit, Python cleaning pipeline, PostgreSQL and a Power BI dashboard.

📊 What the data shows:
• Marketing/Sales is the largest job function: 17% of all ads
• Only 27.5% of ads disclose salary. Where they do, the median is Tk 18,500/month for entry-level, Tk 27,500 for mid-level and Tk 46,250 for senior roles
• 31.5% of postings are open to fresh graduates. A bachelor's is the most common requirement, and BBA/MBA the most requested field
• Remote work is rare: 0.9% remote, 0.3% hybrid
• Dhaka division holds about 63% of postings
• For data careers: Data Analyst ads outnumber Data Scientist ads about 5 to 1

🔍 The part I learned most from: the dataset had 231,112 rows but only 5,236 real postings. Each ad was repeated about 44 times under different category labels. Catching that before analysing anything changed every number.

🛠 Built with Python (pandas, scikit-learn), 31 PostgreSQL queries (CTEs, window functions, percentiles), Power BI, and 33 automated tests.

⚠️ Limits: one snapshot, formal-sector jobs only, and most ads hide pay or skills. Full details are in the repo.

Code, SQL and charts: [GitHub link]

Feedback from anyone working in hiring or analytics in Bangladesh is very welcome.

#DataAnalytics #Python #SQL #PowerBI #Bangladesh #JobMarket #DataAnalyst
