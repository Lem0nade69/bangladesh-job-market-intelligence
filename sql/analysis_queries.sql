-- =====================================================================
-- Bangladesh Job Market Intelligence - analytical queries
-- Every query reads v_jobs (duplicate ads removed) or v_salary
-- (disclosed, plausible, non-outlier salaries only).
-- Salary results always report n; groups with n < 10 are suppressed.
-- Run all:  psql -d bd_jobs -f sql/analysis_queries.sql
-- =====================================================================


-- ---------------------------------------------------------------------
-- A. MARKET OVERVIEW
-- ---------------------------------------------------------------------

-- Q01. Headline numbers for the dashboard cards
SELECT COUNT(*)                                             AS postings,
       COUNT(DISTINCT company_name) FILTER (WHERE NOT company_anonymous) AS named_employers,
       SUM(COALESCE(vacancies, 1))                          AS vacancies_est,
       ROUND(100.0 * AVG(salary_disclosed::int), 1)         AS pct_salary_disclosed,
       ROUND(100.0 * AVG(company_anonymous::int), 1)        AS pct_confidential_employer,
       MIN(collection_date)                                 AS first_collected,
       MAX(collection_date)                                 AS last_collected
FROM v_jobs;

-- Q02. Which industries are hiring the most? (objective 1)
SELECT industry,
       COUNT(*)                                             AS postings,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)   AS pct_of_postings,
       RANK() OVER (ORDER BY COUNT(*) DESC)                 AS rank
FROM v_jobs
GROUP BY industry
ORDER BY postings DESC;

-- Q03. Postings by division and district, with each district's share of its division
SELECT division, location AS district,
       COUNT(*) AS postings,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY division), 1) AS pct_within_division
FROM v_jobs
WHERE NOT is_overseas
GROUP BY division, location
ORDER BY division, postings DESC;

-- Q04. Employment type distribution
SELECT employment_type, COUNT(*) AS postings,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM v_jobs GROUP BY employment_type ORDER BY postings DESC;

-- Q05. Remote / hybrid / on-site share (objective 7), overall and for IT roles
SELECT work_mode,
       COUNT(*) AS all_postings,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_all,
       COUNT(*) FILTER (WHERE is_it_role) AS it_postings,
       ROUND(100.0 * COUNT(*) FILTER (WHERE is_it_role)
             / NULLIF(SUM(COUNT(*) FILTER (WHERE is_it_role)) OVER (), 0), 1) AS pct_it
FROM v_jobs GROUP BY work_mode ORDER BY all_postings DESC;


-- ---------------------------------------------------------------------
-- B. EMPLOYERS
-- ---------------------------------------------------------------------

-- Q06. Top 15 hiring companies (objective 6), confidential ads excluded
SELECT company_name, industry_mode AS main_industry, postings, vacancies_est
FROM (
    SELECT company_name,
           MODE() WITHIN GROUP (ORDER BY industry) AS industry_mode,
           COUNT(*)                                 AS postings,
           SUM(COALESCE(vacancies, 1))              AS vacancies_est,
           DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS rnk
    FROM v_jobs
    WHERE NOT company_anonymous
    GROUP BY company_name
) t
WHERE rnk <= 15
ORDER BY postings DESC, company_name;

-- Q07. Top 3 employers within each industry (window ranking per partition)
WITH company_counts AS (
    SELECT industry, company_name, COUNT(*) AS postings
    FROM v_jobs WHERE NOT company_anonymous
    GROUP BY industry, company_name
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY industry ORDER BY postings DESC, company_name) AS rn
    FROM company_counts
)
SELECT industry, rn AS rank_in_industry, company_name, postings
FROM ranked WHERE rn <= 3
ORDER BY industry, rn;

-- Q08. Market concentration: share of postings from the top 10 employers
WITH c AS (
    SELECT company_name, COUNT(*) AS postings
    FROM v_jobs WHERE NOT company_anonymous GROUP BY company_name
)
SELECT ROUND(100.0 * SUM(postings) FILTER (WHERE rnk <= 10) / SUM(postings), 1) AS pct_top10_employers
FROM (SELECT *, ROW_NUMBER() OVER (ORDER BY postings DESC) AS rnk FROM c) x;


-- ---------------------------------------------------------------------
-- C. SKILLS
-- ---------------------------------------------------------------------

-- Q09. Top 25 technical skills and their share of postings (objective 2)
SELECT s.skill, s.skill_type,
       COUNT(DISTINCT s.job_id) AS postings,
       ROUND(100.0 * COUNT(DISTINCT s.job_id) / (SELECT COUNT(*) FROM v_jobs), 1) AS pct_of_postings
FROM job_skills s JOIN v_jobs j USING (job_id)
WHERE s.skill_type <> 'soft'
GROUP BY s.skill, s.skill_type
ORDER BY postings DESC
LIMIT 25;

-- Q10. Most requested non-technical skills
SELECT skill, COUNT(DISTINCT job_id) AS postings
FROM job_skills JOIN v_jobs USING (job_id)
WHERE skill_type = 'soft'
GROUP BY skill ORDER BY postings DESC;

-- Q11. Programming languages in IT postings (objective 3)
SELECT s.skill AS language,
       COUNT(DISTINCT s.job_id) AS it_postings,
       ROUND(100.0 * COUNT(DISTINCT s.job_id)
             / (SELECT COUNT(*) FROM v_jobs WHERE is_it_role), 1) AS pct_of_it_postings
FROM job_skills s JOIN v_jobs j USING (job_id)
WHERE s.skill_type = 'language' AND j.is_it_role
GROUP BY s.skill ORDER BY it_postings DESC;

-- Q12. Required vs preferred: which skills are "nice to have" most often?
SELECT skill,
       COUNT(*) FILTER (WHERE requirement = 'Required')  AS required,
       COUNT(*) FILTER (WHERE requirement = 'Preferred') AS preferred,
       ROUND(100.0 * COUNT(*) FILTER (WHERE requirement = 'Preferred') / COUNT(*), 1) AS pct_preferred
FROM job_skills JOIN v_jobs USING (job_id)
GROUP BY skill HAVING COUNT(*) >= 10
ORDER BY pct_preferred DESC;

-- Q13. Skills that most often appear together (self-join)
SELECT a.skill AS skill_a, b.skill AS skill_b, COUNT(*) AS postings_with_both
FROM job_skills a
JOIN job_skills b ON a.job_id = b.job_id AND a.skill < b.skill
JOIN v_jobs j ON j.job_id = a.job_id
WHERE a.skill_type <> 'soft' AND b.skill_type <> 'soft'
GROUP BY a.skill, b.skill
ORDER BY postings_with_both DESC
LIMIT 20;

-- Q14. Lift: how much more likely is skill B when skill A is present?
--      lift > 1 means the pair co-occurs more than chance.
WITH n AS (SELECT COUNT(*)::numeric AS total FROM v_jobs),
     single AS (
         SELECT skill, COUNT(DISTINCT job_id) AS cnt
         FROM job_skills JOIN v_jobs USING (job_id) GROUP BY skill
     ),
     pairs AS (
         SELECT a.skill AS a, b.skill AS b, COUNT(DISTINCT a.job_id) AS both_cnt
         FROM job_skills a JOIN job_skills b ON a.job_id = b.job_id AND a.skill < b.skill
         JOIN v_jobs j ON j.job_id = a.job_id
         GROUP BY a.skill, b.skill
     )
SELECT p.a, p.b, p.both_cnt,
       ROUND((p.both_cnt * n.total) / (sa.cnt * sb.cnt), 2) AS lift
FROM pairs p
JOIN single sa ON sa.skill = p.a
JOIN single sb ON sb.skill = p.b
CROSS JOIN n
WHERE p.both_cnt >= 10
ORDER BY lift DESC
LIMIT 20;


-- ---------------------------------------------------------------------
-- D. SALARY  (v_salary only; n always shown; n < 10 suppressed)
-- ---------------------------------------------------------------------

-- Q15. Salary coverage: how much of each industry discloses pay?
SELECT industry,
       COUNT(*) AS postings,
       COUNT(*) FILTER (WHERE salary_flag = 'ok') AS usable_salaries,
       ROUND(100.0 * COUNT(*) FILTER (WHERE salary_flag = 'ok') / COUNT(*), 1) AS pct_usable
FROM v_jobs GROUP BY industry ORDER BY postings DESC;

-- Q16. Salary distribution by experience level (objective 5): median & quartiles
SELECT experience_level,
       COUNT(*) AS n,
       PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY salary_mid_monthly_bdt)::int AS p25,
       PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY salary_mid_monthly_bdt)::int AS median,
       PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY salary_mid_monthly_bdt)::int AS p75
FROM v_salary
GROUP BY experience_level
HAVING COUNT(*) >= 10
ORDER BY CASE experience_level WHEN 'Entry' THEN 1 WHEN 'Mid' THEN 2 WHEN 'Senior' THEN 3 ELSE 4 END;

-- Q17. Median salary by standardised job title (objective 4)
SELECT job_title_std, COUNT(*) AS n,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_monthly_bdt_min)::int AS median_min,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_monthly_bdt_max)::int AS median_max,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_mid_monthly_bdt)::int AS median_mid
FROM v_salary
GROUP BY job_title_std HAVING COUNT(*) >= 10
ORDER BY median_mid DESC;

-- Q18. Median salary by industry, ranked, with the gap to the overall median
WITH overall AS (
    SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_mid_monthly_bdt) AS med FROM v_salary
), by_ind AS (
    SELECT industry, COUNT(*) AS n,
           PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_mid_monthly_bdt) AS med
    FROM v_salary GROUP BY industry HAVING COUNT(*) >= 10
)
SELECT b.industry, b.n, b.med::int AS median_monthly_bdt,
       ROUND((100.0 * (b.med - o.med) / o.med)::numeric, 1) AS pct_vs_overall,
       RANK() OVER (ORDER BY b.med DESC) AS rank
FROM by_ind b CROSS JOIN overall o
ORDER BY rank;

-- Q19. Skills associated with higher advertised salaries (IT roles)
--      Compares median salary of postings WITH vs WITHOUT each skill.
WITH it_sal AS (SELECT * FROM v_salary WHERE is_it_role),
skill_med AS (
    SELECT s.skill, COUNT(DISTINCT j.job_id) AS n_with,
           PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY j.salary_mid_monthly_bdt) AS med_with
    FROM it_sal j JOIN job_skills s USING (job_id)
    WHERE s.skill_type <> 'soft'
    GROUP BY s.skill HAVING COUNT(DISTINCT j.job_id) >= 10
)
SELECT m.skill, m.n_with, m.med_with::int AS median_with,
       (SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_mid_monthly_bdt)
          FROM it_sal x
         WHERE NOT EXISTS (SELECT 1 FROM job_skills y WHERE y.job_id = x.job_id AND y.skill = m.skill)
       )::int AS median_without
FROM skill_med m
ORDER BY median_with DESC;
-- Note: association, not causation - senior roles list more skills.


-- ---------------------------------------------------------------------
-- E. CAREER OPPORTUNITIES
-- ---------------------------------------------------------------------

-- Q20. Entry-level vs mid vs senior: volume, education and salary disclosure
SELECT experience_level,
       COUNT(*) AS postings,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct,
       MODE() WITHIN GROUP (ORDER BY education_requirements) AS most_common_education,
       ROUND(100.0 * AVG(salary_disclosed::int), 1) AS pct_salary_disclosed,
       ROUND(AVG(minimum_experience), 1) AS avg_min_years
FROM v_jobs GROUP BY experience_level ORDER BY postings DESC;

-- Q21. What do postings open to fresh graduates ask for? (objective 9)
WITH fresh AS (
    SELECT job_id FROM v_jobs WHERE fresher_allowed OR experience_level = 'Entry'
)
SELECT s.skill, COUNT(DISTINCT s.job_id) AS postings,
       ROUND(100.0 * COUNT(DISTINCT s.job_id) / (SELECT COUNT(*) FROM fresh), 1) AS pct_of_fresher_postings
FROM job_skills s JOIN fresh USING (job_id)
GROUP BY s.skill ORDER BY postings DESC LIMIT 15;

-- Q22. Minimum education required, overall and for fresher-friendly roles (objective 8)
SELECT education_requirements,
       COUNT(*) AS all_postings,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_all,
       COUNT(*) FILTER (WHERE fresher_allowed) AS fresher_postings
FROM v_jobs GROUP BY education_requirements ORDER BY all_postings DESC;

-- Q23. Data Analyst vs Data Scientist vs Software Engineer vs other IT (objective 10)
SELECT job_title_std,
       COUNT(*) AS postings,
       ROUND(100.0 * AVG((experience_level = 'Entry')::int), 1) AS pct_entry,
       ROUND(AVG(minimum_experience), 1) AS avg_min_years,
       ROUND(100.0 * AVG((work_mode IN ('Remote', 'Hybrid'))::int), 1) AS pct_remote_hybrid,
       COUNT(*) FILTER (WHERE salary_flag = 'ok') AS n_salary,
       CASE WHEN COUNT(*) FILTER (WHERE salary_flag = 'ok') >= 10 THEN
            (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_mid_monthly_bdt)
                 FILTER (WHERE salary_flag = 'ok'))::int END AS median_salary
FROM v_jobs
WHERE is_it_role
GROUP BY job_title_std
ORDER BY postings DESC;

-- Q24. Top 5 skills per IT role family (ranking inside each partition)
WITH role_skill AS (
    SELECT j.job_title_std, s.skill, COUNT(DISTINCT s.job_id) AS postings
    FROM v_jobs j JOIN job_skills s USING (job_id)
    WHERE j.is_it_role AND s.skill_type <> 'soft'
    GROUP BY j.job_title_std, s.skill
)
SELECT job_title_std, skill, postings, rnk
FROM (SELECT *, DENSE_RANK() OVER (PARTITION BY job_title_std ORDER BY postings DESC) AS rnk
      FROM role_skill) r
WHERE rnk <= 5
ORDER BY job_title_std, rnk, skill;

-- Q25. Skills Data Analysts are asked for that Data Scientists are not (and vice versa)
WITH da AS (SELECT DISTINCT skill FROM job_skills JOIN v_jobs USING (job_id) WHERE job_title_std = 'Data Analyst'),
     ds AS (SELECT DISTINCT skill FROM job_skills JOIN v_jobs USING (job_id) WHERE job_title_std = 'Data Scientist')
SELECT 'Only Data Analyst' AS side, skill FROM da WHERE skill NOT IN (SELECT skill FROM ds)
UNION ALL
SELECT 'Only Data Scientist', skill FROM ds WHERE skill NOT IN (SELECT skill FROM da)
ORDER BY side, skill;


-- ---------------------------------------------------------------------
-- F. TIME & DATA QUALITY
-- ---------------------------------------------------------------------

-- Q26. Week-on-week: postings per snapshot and change vs previous week (LAG)
SELECT o.snapshot_id, COUNT(*) AS postings_live,
       COUNT(*) - LAG(COUNT(*)) OVER (ORDER BY o.snapshot_id) AS change_vs_prev
FROM observations o JOIN v_jobs v ON v.job_id = o.job_id
GROUP BY o.snapshot_id ORDER BY o.snapshot_id;

-- Q27. How long do ads stay open? (deadline minus posting date)
SELECT industry,
       COUNT(*) AS n,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY application_deadline - posting_date) AS median_days_open
FROM v_jobs
WHERE application_deadline IS NOT NULL AND posting_date IS NOT NULL
  AND application_deadline >= posting_date
GROUP BY industry HAVING COUNT(*) >= 10
ORDER BY median_days_open DESC;

-- Q28. Data-quality audit: missing or unclassified values per field
SELECT 'industry unclassified'   AS check_name, COUNT(*) FILTER (WHERE industry = 'Unclassified') AS rows FROM v_jobs
UNION ALL SELECT 'title family = Other',   COUNT(*) FILTER (WHERE job_title_std = 'Other') FROM v_jobs
UNION ALL SELECT 'experience not stated',  COUNT(*) FILTER (WHERE experience_level = 'Not stated') FROM v_jobs
UNION ALL SELECT 'education not stated',   COUNT(*) FILTER (WHERE education_requirements = 'Not stated') FROM v_jobs
UNION ALL SELECT 'location unclear',       COUNT(*) FILTER (WHERE location = 'Other / unclear') FROM v_jobs
UNION ALL SELECT 'salary not disclosed',   COUNT(*) FILTER (WHERE NOT salary_disclosed) FROM v_jobs
UNION ALL SELECT 'salary implausible',     COUNT(*) FILTER (WHERE salary_flag = 'implausible') FROM v_jobs
UNION ALL SELECT 'duplicate ads removed',  (SELECT COUNT(*) FROM jobs WHERE is_duplicate);


-- ---------------------------------------------------------------------
-- G. CATEGORIES & FIELDS OF STUDY
-- ---------------------------------------------------------------------

-- Q29. BDJobs job categories, with their group and share (window over groups)
SELECT category_group, source_category,
       COUNT(*) AS postings,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_all,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY category_group), 1) AS pct_within_group
FROM v_jobs
GROUP BY category_group, source_category
ORDER BY category_group, postings DESC;

-- Q30. Which fields of study do employers name? (string_to_array + unnest)
SELECT field, COUNT(*) AS postings,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM v_jobs WHERE fields_of_study <> ''), 1) AS pct_of_ads_naming_a_field
FROM v_jobs, unnest(string_to_array(fields_of_study, '|')) AS field
WHERE fields_of_study <> ''
GROUP BY field ORDER BY postings DESC;

-- Q31. Median advertised salary by field of study (n >= 10)
SELECT field, COUNT(*) AS n,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary_mid_monthly_bdt)::int AS median_monthly_bdt
FROM v_salary, unnest(string_to_array(fields_of_study, '|')) AS field
WHERE fields_of_study <> ''
GROUP BY field HAVING COUNT(*) >= 10
ORDER BY median_monthly_bdt DESC;
