# Key findings: Bangladesh job market on BDJobs (snapshot of 15 June 2026)

**Data:** 5,205 unique BDJobs postings live on ~15 June 2026, from the secondary dataset `Cleaned_BDJobs.csv` (231,112 rows; each posting repeated ~44 times, collapsed by this project). 20,361 vacancies advertised.
Every number below is reproducible from `reports/eda_summary.json` and `sql/analysis_queries.sql`. Read `reports/limitations.md` before quoting.

## 1. Who is hiring
- **By industry** (inferred from employer names): Garments & Textile **11.1 %**, Pharmaceuticals & Healthcare **10.2 %**, Manufacturing & FMCG **8.2 %**, Education **7.3 %**, IT & Software **5.9 %**, Banking & Finance **5.7 %**. 34 % could not be assigned an industry, mostly multi-sector conglomerates.
- **By job function** (BDJobs category): **Marketing/Sales is the largest at 17.0 %** (886 ads), nearly double the next category, Garments/Textile (8.6 %). Skilled trades (drivers, electricians, cooks, guards…) are 9.0 % of ads.
- **Employers are fragmented:** 2,816 named employers; the top 10 hold only **4.0 %** of postings. Most active: IAHS Chattogram (35), Greenland Group (25), ACI (23), Akij Resources (21), Epyllion (20). 4.7 % of ads hide the employer.

## 2. Where
- **Dhaka division: ~63 %** of postings; "anywhere / several divisions": 18 %; Chattogram: 8 %. Every other division is under 2 %.
- Within Dhaka division, the industrial districts **Gazipur (327)** and **Narayanganj (104)** are the largest after Dhaka city.

## 3. How
- **On-site: 73.9 %** · not stated: 25.0 % · **remote: 0.9 % · hybrid: 0.3 %**. Even among IT roles, only 2.8 % are remote or hybrid.
- Full-time: 88.3 % · contract: 3.2 % · internship: 3.0 % · part-time: 0.6 %.

## 4. What employers ask for
- **Education:** a bachelor's degree is the most common minimum (**46.1 %**); diploma 9.2 %, HSC 5.5 %, SSC 4.0 %, master's 4.2 %; not stated 27.6 %.
- **Fields of study** (named in 52 % of ads): **Business (BBA/MBA) 1,264 ads**, Management/HRM 482, Marketing 402, Accounting/Finance 328, Textile Engineering 266, CSE 247, EEE 243.
- **Technical skills are rarely listed:** only 136 of 5,205 ads name one (ERP/SAP 30, digital-marketing tools 21, Excel 19). Most rows in this dataset have no description text, so these counts are lower bounds.

## 5. Pay (disclosed salaries only)
- Only **27.5 %** of ads disclose salary (1,377 usable).
- **Median advertised monthly salary: Tk 23,000** (middle half Tk 17,500–35,000).
- **By experience:** Entry **Tk 18,500** (n=470) → Mid **Tk 27,500** (n=490) → Senior **Tk 46,250** (n=214). Mid-level is about +49 % on entry; senior is about 2.5× entry.
- **Disclosure falls with seniority:** 39 % of entry ads show pay vs 17 % of senior ads, so published salary data skews junior.
- **By field of study** (n ≥ 30): Civil Engineering Tk 37,500, Accounting/Finance Tk 35,891, EEE and Mechanical Tk 35,000, CSE Tk 30,500, BBA/MBA Tk 27,500, Marketing Tk 25,750, Nursing/Health Tk 20,750.
- **By industry** (n ≥ 30): Garments & Textile has the highest median (Tk 34,250), then Banking (Tk 33,000) and NGOs (Tk 32,500). Hospitality (Tk 20,000) and Healthcare (Tk 21,500) are lowest.

## 6. Fresh graduates
- **31.5 % of ads (1,639)** are entry-level or explicitly accept freshers.
- The most fresher-friendly industries are Overseas & HR services (47 %), Sales & Distribution (44 %) and **IT & Software (39 %)**. The least is NGO & Development (19 %).
- Of fresher ads, 45.6 % require a bachelor's; the most-requested fields are BBA/MBA, Management/HRM, Marketing and Accounting. Sales is the most common fresher role.

## 7. IT and data roles
- **212 IT postings (4.1 % of ads):** Software Engineer 56, Full Stack 23, Network/System Admin 23, **Data Analyst 22**, IT Support 22, QA 20, Mobile 13, **Data Scientist 4**.
- **Data analyst roles outnumber data scientist roles about 5 to 1** on BDJobs; analyst roles are the realistic entry point into data careers.

## What this dataset cannot answer
- Programming-language demand, skill combinations, and Data Analyst vs Data Scientist skill gaps: too few ads contain skill text (charts suppressed rather than shown on 1–5 mentions).
- Trends over time: one snapshot only.
- The wider labour market: BDJobs covers formal, mostly urban hiring.

_Thamim Khan · Roll 2123027_
