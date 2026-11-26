# Candidate Relevance Labeling Guide (data/labeled/LABELING_GUIDE.md)

## Purpose
This guide establishes an objective, reproducible ground-truth labeling rubric for human annotators evaluating synthetic resumes against Job Descriptions (JDs). Ground-truth scores from this labeling guide serve as the benchmark against which model metrics (NDCG@k, Precision@k, Spearman rank correlation) are calculated.

---

## 4-Tier Relevance Grading Scale

| Score | Label | Description | Criteria |
| :---: | :--- | :--- | :--- |
| **0** | **No Match** | Irrelevant candidate | Candidate belongs to a completely different domain (e.g., HR, Sales, Secondary Education, Marketing) with no transferable technical skills or relevant experience for the target role. |
| **1** | **Weak Match** | Marginal / Partial fit | Candidate possesses superficial keyword overlap (e.g., Frontend dev applying to Backend role, general IT specialist, or keyword-stuffed resume with zero actual practical experience). Missing core required skills or significant experience shortfall. |
| **2** | **Good Match** | Qualified candidate | Candidate satisfies majority ($>70\%$) of required skills and meets or closely approaches the experience requirement. Has relevant background in the field with reasonable domain alignment. |
| **3** | **Strong Match** | Top candidate / Direct fit | Candidate matches all primary required skills, exceeds or fully meets the target experience level, demonstrates clear project accomplishments, and holds preferred qualifications. |

---

## Role-Specific Evaluation Rubrics

### JD 1: Data Scientist (`jd_01_data_scientist.txt`)
- **Required**: Python, Machine Learning, SQL, Statistics, Scikit-Learn, NLP, 3+ years experience.
- **Score 3**: Strong Python + Scikit-Learn + NLP + SQL + statistics with $\ge 3$ years of applied ML experience.
- **Score 2**: Solid Python + basic ML + SQL with 2–3 years experience, or strong analytics candidate with active scikit-learn models.
- **Score 1**: College fresher with only class assignments, or full stack / frontend developer with minor Python knowledge.
- **Score 0**: Non-technical or pure sales/marketing candidate.

### JD 2: Backend Developer (`jd_02_backend_developer.txt`)
- **Required**: Python or Node.js, REST APIs, SQL (PostgreSQL/MySQL), Docker, Git, 2+ years experience.
- **Score 3**: Dedicated backend experience ($\ge 2$ yrs) building RESTful APIs with Python/Node.js, SQL database design, Docker, and Git.
- **Score 2**: Backend developer with 1–2 years experience, or full-stack developer with 50%+ backend focus covering APIs and SQL.
- **Score 1**: Pure Frontend developer (React/Vue/CSS only) or UI designer with little to no server-side API or database experience.
- **Score 0**: HR, Teacher, Sales, Marketer with no software engineering background.

### JD 3: Data Analyst (`jd_03_data_analyst.txt`)
- **Required**: SQL, Microsoft Excel (Advanced), Power BI or Tableau, Statistics, Reporting, 1–2+ years experience.
- **Score 3**: Direct experience ($\ge 1.5$ yrs) building Power BI/Tableau dashboards, complex SQL queries, and advanced Excel reports.
- **Score 2**: Candidate with strong SQL and Excel but limited BI dashboard tool usage, or Junior Analyst with 1 year experience.
- **Score 1**: General office administrator using basic Excel spreadsheets without SQL or BI tools.
- **Score 0**: Software backend developer without analytics/reporting focus, or non-data roles.

---

## Annotation Rules & Independence
1. Annotators must inspect candidate resumes independently without looking at model-generated similarity scores or generation manifests.
2. Record annotations directly in `data/labeled/labels_template.csv` under the `relevance` column (`0`, `1`, `2`, or `3`).
3. Optional comments or observations can be recorded in the `notes` column.
