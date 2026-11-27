# Error Analysis Report (Held-Out Test Set, N = 15 Resumes per JD)

This report identifies the top ranking anomalies on the test set for human diagnostic review.
- **False Negatives**: Candidates with high human relevance (label 2 or 3) that the model ranked lowest.
- **False Positives**: Candidates with low human relevance (label 0 or 1) that the model ranked highest.

## Job Description: `jd_01_data_scientist`

### Worst False Positives (Human Label 0 or 1, Ranked High by Model)

#### Model Rank #1 — `resume_07` (Human Label: 1/3)
- **Final Score**: `0.9440` (TF-IDF: `0.1636`, Skills: `0.9200`, Experience: `1.0000` [3.0 yrs vs 3.0 req])
- **Matched Skills**: deep learning, docker, git, machine learning, natural language processing, numpy, pandas, python, pytorch, scikit-learn, sql, tensorflow, tf-idf
- **Missing Skills**: statistics
- **Annotator Note**: *"Hesitation: Keyword stuffing with 30+ buzzwords but only junior assistant experience"*

#### Model Rank #5 — `resume_14` (Human Label: 1/3)
- **Final Score**: `0.4820` (TF-IDF: `0.0434`, Skills: `0.2600`, Experience: `1.0000` [9.0 yrs vs 3.0 req])
- **Matched Skills**: docker, git, python, sql
- **Missing Skills**: deep learning, machine learning, natural language processing, numpy, pandas, pytorch, scikit-learn, statistics, tensorflow, tf-idf
- **Annotator Note**: *"Senior backend architect with Python and SQL but strictly systems focus"*

#### Model Rank #6 — `resume_12` (Human Label: 1/3)
- **Final Score**: `0.4820` (TF-IDF: `0.0264`, Skills: `0.2600`, Experience: `1.0000` [4.0 yrs vs 3.0 req])
- **Matched Skills**: docker, git, python, sql
- **Missing Skills**: deep learning, machine learning, natural language processing, numpy, pandas, pytorch, scikit-learn, statistics, tensorflow, tf-idf
- **Annotator Note**: *"C++ and Python systems developer with no data science/ML"*

### Worst False Negatives (Human Label 2 or 3, Ranked Low by Model)

#### Model Rank #7 — `resume_17` (Human Label: 2/3)
- **Final Score**: `0.4120` (TF-IDF: `0.0539`, Skills: `0.1600`, Experience: `1.0000` [6.0 yrs vs 3.0 req])
- **Matched Skills**: sql, statistics
- **Missing Skills**: deep learning, docker, git, machine learning, natural language processing, numpy, pandas, python, pytorch, scikit-learn, tensorflow, tf-idf
- **Annotator Note**: *"Hesitation: Strong SQL and stats foundation with 6 yrs but lacks scikit-learn and NLP"*

#### Model Rank #4 — `resume_06` (Human Label: 3/3)
- **Final Score**: `0.7410` (TF-IDF: `0.2404`, Skills: `0.6300`, Experience: `1.0000` [8.0 yrs vs 3.0 req])
- **Matched Skills**: docker, git, machine learning, natural language processing, python, pytorch, scikit-learn, sql, statistics
- **Missing Skills**: deep learning, numpy, pandas, tensorflow, tf-idf
- **Annotator Note**: *"Top candidate: 8 yrs lead ML with NLP and Docker exceeding requirements"*

#### Model Rank #3 — `resume_01` (Human Label: 3/3)
- **Final Score**: `0.7620` (TF-IDF: `0.2693`, Skills: `0.6600`, Experience: `1.0000` [6.0 yrs vs 3.0 req])
- **Matched Skills**: docker, git, machine learning, natural language processing, pandas, python, scikit-learn, sql, statistics
- **Missing Skills**: deep learning, numpy, pytorch, tensorflow, tf-idf
- **Annotator Note**: *"Direct fit: Senior ML practitioner with scikit-learn and NLP"*

---

## Job Description: `jd_02_backend_developer`

### Worst False Positives (Human Label 0 or 1, Ranked High by Model)

#### Model Rank #1 — `resume_07` (Human Label: 1/3)
- **Final Score**: `0.7433` (TF-IDF: `0.0703`, Skills: `0.6333`, Experience: `1.0000` [3.0 yrs vs 2.0 req])
- **Matched Skills**: aws, azure, docker, git, javascript, linux, node.js, python, sql
- **Missing Skills**: caching, express, fastapi, flask, redis, shell
- **Annotator Note**: *"Mentions Python Docker SQL buzzwords but lacks real project depth"*

#### Model Rank #8 — `resume_02` (Human Label: 1/3)
- **Final Score**: `0.4245` (TF-IDF: `0.0421`, Skills: `0.1778`, Experience: `1.0000` [5.0 yrs vs 2.0 req])
- **Matched Skills**: python, sql
- **Missing Skills**: aws, azure, caching, docker, express, fastapi, flask, git, javascript, linux, node.js, redis, shell
- **Annotator Note**: *"Python and SQL overlap but lacks REST APIs and Docker"*

#### Model Rank #9 — `resume_13` (Human Label: 1/3)
- **Final Score**: `0.3989` (TF-IDF: `0.1160`, Skills: `0.3556`, Experience: `0.5000` [1.0 yrs vs 2.0 req])
- **Matched Skills**: docker, git, python, sql
- **Missing Skills**: aws, azure, caching, express, fastapi, flask, javascript, linux, node.js, redis, shell
- **Annotator Note**: *"Hesitation: Exact tech match with Django REST Postgres Docker but 0 industry years"*

### Worst False Negatives (Human Label 2 or 3, Ranked Low by Model)

#### Model Rank #7 — `resume_15` (Human Label: 2/3)
- **Final Score**: `0.4611` (TF-IDF: `0.1347`, Skills: `0.4444`, Experience: `0.5000` [1.0 yrs vs 2.0 req])
- **Matched Skills**: docker, flask, git, python, sql
- **Missing Skills**: aws, azure, caching, express, fastapi, javascript, linux, node.js, redis, shell
- **Annotator Note**: *"Hesitation: Complete tech stack with Python Flask REST Docker SQL but 1 yr vs 2 yrs target"*

#### Model Rank #6 — `resume_24` (Human Label: 2/3)
- **Final Score**: `0.4867` (TF-IDF: `0.0671`, Skills: `0.2667`, Experience: `1.0000` [5.0 yrs vs 2.0 req])
- **Matched Skills**: git, javascript, node.js
- **Missing Skills**: aws, azure, caching, docker, express, fastapi, flask, linux, python, redis, shell, sql
- **Annotator Note**: *"Hesitation: 5 yrs web experience with node.js tooling and Git though UI focused"*

#### Model Rank #5 — `resume_01` (Human Label: 2/3)
- **Final Score**: `0.5489` (TF-IDF: `0.0384`, Skills: `0.3556`, Experience: `1.0000` [6.0 yrs vs 2.0 req])
- **Matched Skills**: docker, git, python, sql
- **Missing Skills**: aws, azure, caching, express, fastapi, flask, javascript, linux, node.js, redis, shell
- **Annotator Note**: *"Hesitation: Strong Python/SQL/Docker senior but ML focused rather than REST APIs"*

---

## Job Description: `jd_03_data_analyst`

### Worst False Positives (Human Label 0 or 1, Ranked High by Model)

#### Model Rank #3 — `resume_07` (Human Label: 1/3)
- **Final Score**: `0.7700` (TF-IDF: `0.0608`, Skills: `0.6714`, Experience: `1.0000` [3.0 yrs vs 1.0 req])
- **Matched Skills**: business intelligence, excel, pandas, power bi, python, sql, tableau
- **Missing Skills**: dashboards, data analysis, reporting, statistics
- **Annotator Note**: *"Mentions Excel Tableau SQL buzzwords but lacks real analytical depth"*

#### Model Rank #4 — `resume_20` (Human Label: 1/3)
- **Final Score**: `0.6550` (TF-IDF: `0.1288`, Skills: `0.5071`, Experience: `1.0000` [1.0 yrs vs 1.0 req])
- **Matched Skills**: excel, reporting, sql, statistics, tableau
- **Missing Skills**: business intelligence, dashboards, data analysis, pandas, power bi, python
- **Annotator Note**: *"Hesitation: Perfect academic toolset with Excel Tableau SQL but 0 industry years"*

#### Model Rank #8 — `resume_15` (Human Label: 1/3)
- **Final Score**: `0.4150` (TF-IDF: `0.0206`, Skills: `0.1643`, Experience: `1.0000` [1.0 yrs vs 1.0 req])
- **Matched Skills**: python, sql
- **Missing Skills**: business intelligence, dashboards, data analysis, excel, pandas, power bi, reporting, statistics, tableau
- **Annotator Note**: *"SQL queries only"*

### Worst False Negatives (Human Label 2 or 3, Ranked Low by Model)

#### Model Rank #7 — `resume_02` (Human Label: 2/3)
- **Final Score**: `0.4950` (TF-IDF: `0.0450`, Skills: `0.2786`, Experience: `1.0000` [5.0 yrs vs 1.0 req])
- **Matched Skills**: python, sql, statistics
- **Missing Skills**: business intelligence, dashboards, data analysis, excel, pandas, power bi, reporting, tableau
- **Annotator Note**: *"Strong SQL and statistics but primarily predictive modeling over BI dashboards"*

#### Model Rank #6 — `resume_06` (Human Label: 2/3)
- **Final Score**: `0.4950` (TF-IDF: `0.0499`, Skills: `0.2786`, Experience: `1.0000` [8.0 yrs vs 1.0 req])
- **Matched Skills**: python, sql, statistics
- **Missing Skills**: business intelligence, dashboards, data analysis, excel, pandas, power bi, reporting, tableau
- **Annotator Note**: *"Deep SQL and statistical analysis; overqualified for junior analyst role"*

#### Model Rank #5 — `resume_01` (Human Label: 2/3)
- **Final Score**: `0.5650` (TF-IDF: `0.0641`, Skills: `0.3786`, Experience: `1.0000` [6.0 yrs vs 1.0 req])
- **Matched Skills**: data analysis, pandas, python, sql, statistics
- **Missing Skills**: business intelligence, dashboards, excel, power bi, reporting, tableau
- **Annotator Note**: *"Hesitation: Overqualified in ML; strong SQL and statistics but lacks Power BI/Tableau"*

---
