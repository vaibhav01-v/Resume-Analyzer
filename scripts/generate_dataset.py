"""Reproducible Synthetic Resume Dataset Generator.

Generates 30 synthetic resumes (PDF, DOCX, TXT) in data/raw/
and records the generation metadata in scripts/manifest.json.
All names, emails, and phone numbers are completely fictional.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from docx import Document
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

PROFILES: List[Dict[str, Any]] = [
    # 1-8: Data Science & ML Profiles
    {
        "id": "resume_01",
        "name": "Morgan Davis",
        "email": "morgan.davis@example.com",
        "phone": "555-0101",
        "format": "pdf",
        "role": "Data Scientist",
        "experience_years": 6.0,
        "tricky_case": "Senior DS using synonym 'ML' and 'scikit-learn'",
        "summary": "Senior Data Scientist with 6 years experience architecting ML models and NLP pipelines for predictive intelligence.",
        "skills": [
            "Python",
            "ML",
            "scikit-learn",
            "SQL",
            "Statistics",
            "NLP",
            "Pandas",
            "Git",
            "Docker",
        ],
        "experience": [
            "Senior Data Scientist | DataNova Labs (2021 - Present): Led ML pipeline development using Python, scikit-learn, and SQL. Deployed NLP topic modeling and classification services on Docker.",
            "Data Scientist | Insight Analytics (2018 - 2021): Conducted exploratory data analysis, statistical hypothesis testing, and built regression models for customer retention forecasting.",
        ],
        "education": "M.S. in Computer Science, State University, 2018.",
    },
    {
        "id": "resume_02",
        "name": "Jordan Lee",
        "email": "jordan.lee@example.com",
        "phone": "555-0102",
        "format": "pdf",
        "role": "Data Scientist",
        "experience_years": 3.0,
        "tricky_case": "Uses full phrases 'machine learning' and 'natural language processing'",
        "summary": "Data Scientist specializing in machine learning, natural language processing, and statistical analytics across relational databases.",
        "skills": [
            "Python",
            "Machine Learning",
            "Natural Language Processing",
            "SQL",
            "Scikit-Learn",
            "Numpy",
            "PostgreSQL",
        ],
        "experience": [
            "Data Scientist | Predictive Solutions (2021 - Present): Developed end-to-end machine learning pipelines. Applied natural language processing techniques including TF-IDF and tokenization for sentiment classification. Engineered complex SQL queries."
        ],
        "education": "B.S. in Statistics and Machine Learning, Tech Institute, 2021.",
    },
    {
        "id": "resume_03",
        "name": "Taylor Kim",
        "email": "taylor.kim@example.com",
        "phone": "555-0103",
        "format": "pdf",
        "role": "Junior Data Scientist",
        "experience_years": 1.0,
        "tricky_case": "Technical tokens: c++, python, scikit-learn",
        "summary": "Junior ML practitioner with strong algorithm fundamentals in c++ and python. Hands-on with scikit-learn and relational data extraction.",
        "skills": ["Python", "c++", "scikit-learn", "SQL", "Statistics", "Pandas", "Git"],
        "experience": [
            "Associate ML Engineer | Algorithmic Labs (2023 - Present): Benchmarked classification algorithms in python with scikit-learn. Optimized data extraction routines using SQL and maintained legacy c++ simulation scripts."
        ],
        "education": "B.S. in Computer Science, Metro University, 2023.",
    },
    {
        "id": "resume_04",
        "name": "Casey Patel",
        "email": "casey.patel@example.com",
        "phone": "555-0104",
        "format": "docx",
        "role": "Data Science Graduate",
        "experience_years": 0.0,
        "tricky_case": "Fresher (0 yrs) with high academic coursework match but zero industry tenure",
        "summary": "Recent graduate passionate about applied mathematics, Python programming, machine learning, and data mining.",
        "skills": ["Python", "Machine Learning", "scikit-learn", "SQL", "Pandas", "Numpy", "Git"],
        "experience": [
            "Academic Capstone Project | University (2023 - 2024): Built an automated resume categorization system using scikit-learn, TF-IDF vectorization, and Python.",
            "Data Science Research Intern | Campus Lab (Summer 2023): Cleaned datasets and extracted statistical distributions using SQL and Pandas.",
        ],
        "education": "B.S. in Data Science, Central University, 2024.",
    },
    {
        "id": "resume_05",
        "name": "Samira Al-Mansoor",
        "email": "samira.mansoor@example.com",
        "phone": "555-0105",
        "format": "pdf",
        "role": "Data Scientist",
        "experience_years": 4.0,
        "tricky_case": "Narrative-only candidate: describes ML and stats in sentences with no bulleted skills section",
        "summary": "Experienced quantitative professional with four years of hands-on data science work. During my career at Nexus Analytics, I routinely implemented predictive modeling and machine learning workflows in Python. I extracted millions of records using SQL from production PostgreSQL clusters and applied rigorous statistical hypothesis testing to validate customer conversion uplift. I authored natural language processing models incorporating scikit-learn and TF-IDF feature extractions, collaborating with cross-functional teams to integrate Dockerized machine learning microservices into production.",
        "skills": [],
        "experience": [
            "Data Scientist | Nexus Analytics (2020 - Present): Designed and deployed predictive algorithms in Python. Evaluated statistical significance and developed text classifiers using scikit-learn and NLP methodologies."
        ],
        "education": "M.S. in Applied Statistics, Coastline College, 2020.",
    },
    {
        "id": "resume_06",
        "name": "David Chen",
        "email": "david.chen@example.com",
        "phone": "555-0106",
        "format": "pdf",
        "role": "Lead Data Scientist",
        "experience_years": 8.0,
        "tricky_case": "Senior Lead (8+ yrs) exceeding all JD requirements",
        "summary": "Lead Data Scientist with 8 years of proven track record leading machine learning, statistical modeling, and NLP initiatives.",
        "skills": [
            "Python",
            "Machine Learning",
            "NLP",
            "scikit-learn",
            "SQL",
            "Statistics",
            "Docker",
            "Git",
            "PyTorch",
            "PostgreSQL",
        ],
        "experience": [
            "Lead Data Scientist | Enterprise AI Corp (2020 - Present): Directing team of 6 engineers. Scaled production machine learning and NLP pipelines using Python, scikit-learn, and Docker.",
            "Senior Data Scientist | CloudMetrics (2016 - 2020): Built classification and regression models in Python; designed analytical SQL queries and conducted A/B testing statistical analyses.",
        ],
        "education": "Ph.D. in Computer Science, Northern University, 2016.",
    },
    {
        "id": "resume_07",
        "name": "Robin Smith",
        "email": "robin.smith@example.com",
        "phone": "555-0107",
        "format": "docx",
        "role": "Junior Analyst / AI Enthusiast",
        "experience_years": 1.0,
        "tricky_case": "Keyword-stuffed resume: lists 35+ technologies with minimal real project depth",
        "summary": "AI enthusiast with exposure to Python, Machine Learning, Deep Learning, NLP, TF-IDF, scikit-learn, PyTorch, TensorFlow, Keras, SQL, PostgreSQL, MySQL, Docker, Kubernetes, AWS, Azure, GCP, Spark, Hadoop, Kafka, C++, Java, Node.js, React, Tableau, Power BI, Excel, Pandas, Numpy, Git, CI/CD, Linux, Agile.",
        "skills": [
            "Python",
            "Machine Learning",
            "NLP",
            "scikit-learn",
            "SQL",
            "Docker",
            "PyTorch",
            "TensorFlow",
            "Kubernetes",
            "AWS",
            "c++",
            "node.js",
        ],
        "experience": [
            "Junior Data Assistant | Global Services (2023 - Present): Updated Excel spreadsheets and shadowed senior engineers working with Python and SQL."
        ],
        "education": "B.A. in General Studies, City College, 2023.",
    },
    {
        "id": "resume_08",
        "name": "Elena Rostova",
        "email": "elena.rostova@example.com",
        "phone": "555-0108",
        "format": "pdf",
        "role": "Data Scientist",
        "experience_years": 2.5,
        "tricky_case": "Uses synonym 'Postgres' instead of 'PostgreSQL'",
        "summary": "Data Scientist with 2.5 years of experience building statistical models, NLP classifiers, and database queries in Postgres.",
        "skills": [
            "Python",
            "scikit-learn",
            "Machine Learning",
            "NLP",
            "Postgres",
            "SQL",
            "Statistics",
            "Git",
        ],
        "experience": [
            "Data Scientist | FinTech Dynamics (2022 - Present): Constructed fraud detection pipelines in Python using scikit-learn. Wrote complex queries against Postgres relational instances. Analyzed textual customer tickets using TF-IDF and NLP."
        ],
        "education": "B.S. in Applied Mathematics, Eastern University, 2022.",
    },
    # 9-16: Backend Developer Profiles
    {
        "id": "resume_09",
        "name": "Marcus Vance",
        "email": "marcus.vance@example.com",
        "phone": "555-0109",
        "format": "pdf",
        "role": "Senior Backend Engineer",
        "experience_years": 7.0,
        "tricky_case": "Technical tokens: node.js, .net, c#, docker",
        "summary": "Senior Backend Architect with 7 years experience designing resilient REST APIs using node.js, c#, and python with docker.",
        "skills": [
            "Python",
            "node.js",
            "c#",
            ".net",
            "Docker",
            "Git",
            "REST APIs",
            "SQL",
            "PostgreSQL",
        ],
        "experience": [
            "Senior Backend Engineer | CloudScale Systems (2020 - Present): Designed microservices in node.js and Python. Standardized Docker deployment pipelines and managed PostgreSQL transactional databases.",
            "Software Developer | Enterprise Integrations (2017 - 2020): Developed enterprise REST APIs utilizing c# and .net with SQL Server databases.",
        ],
        "education": "B.S. in Computer Engineering, Tech State, 2017.",
    },
    {
        "id": "resume_10",
        "name": "Avery Brooks",
        "email": "avery.brooks@example.com",
        "phone": "555-0110",
        "format": "pdf",
        "role": "Backend Developer",
        "experience_years": 3.0,
        "tricky_case": "Python & FastAPI; uses synonym 'Postgres' and 'RESTful APIs'",
        "summary": "Backend Developer specializing in high-performance RESTful APIs built with Python, FastAPI, and Postgres.",
        "skills": ["Python", "FastAPI", "RESTful APIs", "Postgres", "SQL", "Docker", "Git"],
        "experience": [
            "Backend Developer | Streamline API Co (2021 - Present): Developed asynchronous RESTful APIs using Python and FastAPI. Containerized environments with Docker and maintained relational schemas in Postgres."
        ],
        "education": "B.S. in Computer Science, Western College, 2021.",
    },
    {
        "id": "resume_11",
        "name": "Siddharth Rao",
        "email": "siddharth.rao@example.com",
        "phone": "555-0111",
        "format": "docx",
        "role": "Junior Backend Developer",
        "experience_years": 2.0,
        "tricky_case": "Uses synonym 'JS' instead of 'JavaScript' and 'node.js'",
        "summary": "Backend engineer with 2 years of experience developing REST services using JS on node.js and relational SQL databases.",
        "skills": ["JS", "node.js", "REST APIs", "SQL", "MySQL", "Git", "Docker"],
        "experience": [
            "Junior Backend Developer | WebMatrix (2022 - Present): Maintained REST APIs built on node.js and JS. Wrote MySQL queries and automated integration testing with Git."
        ],
        "education": "B.Tech in Information Technology, National Institute, 2022.",
    },
    {
        "id": "resume_12",
        "name": "Katarina Novak",
        "email": "katarina.novak@example.com",
        "phone": "555-0112",
        "format": "pdf",
        "role": "Backend Systems Engineer",
        "experience_years": 4.0,
        "tricky_case": "Technical tokens: c++, python, node.js",
        "summary": "Systems and backend engineer with 4 years background creating low-latency services in c++ and REST endpoints in python and node.js.",
        "skills": ["c++", "Python", "node.js", "Docker", "SQL", "PostgreSQL", "Git", "REST APIs"],
        "experience": [
            "Backend Engineer | HighSpeed Networks (2020 - Present): Engineered core services with c++ and Python FastAPI. Managed Docker containers and normalized PostgreSQL schemas."
        ],
        "education": "B.S. in Software Engineering, Polytechnic University, 2020.",
    },
    {
        "id": "resume_13",
        "name": "Logan Wright",
        "email": "logan.wright@example.com",
        "phone": "555-0113",
        "format": "pdf",
        "role": "Graduate Software Engineer",
        "experience_years": 0.0,
        "tricky_case": "Fresher backend candidate with academic Django and PostgreSQL projects",
        "summary": "Recent CS graduate with deep academic training in Python, REST API development, SQL, and Git version control.",
        "skills": ["Python", "Django", "REST APIs", "SQL", "PostgreSQL", "Git", "Docker"],
        "experience": [
            "Senior Capstone Project | University (2023 - 2024): Designed an e-commerce backend service with Python and Django REST framework backed by PostgreSQL.",
            "Backend Intern | Local Startup (Summer 2023): Assisted in Dockerizing backend microservices and creating unit tests.",
        ],
        "education": "B.S. in Computer Science, State College, 2024.",
    },
    {
        "id": "resume_14",
        "name": "Robert Miller",
        "email": "robert.miller@example.com",
        "phone": "555-0114",
        "format": "docx",
        "role": "Principal Backend Architect",
        "experience_years": 9.0,
        "tricky_case": "Senior (9 yrs) narrative description of distributed systems and REST APIs",
        "summary": "Seasoned backend architect with 9 years of expertise leading backend engineering. Throughout my tenure at Apex Enterprise, I designed distributed REST APIs and event-driven architectures utilizing Python and Node.js. I spearheaded the database migration to high-availability PostgreSQL clusters and containerized entire deployment stacks using Docker and Git pipelines, ensuring 99.99% uptime.",
        "skills": ["Python", "Node.js", "REST APIs", "SQL", "PostgreSQL", "Docker", "Git"],
        "experience": [
            "Principal Architect | Apex Enterprise (2018 - Present): Led backend modernization converting monolithic systems into Dockerized Python REST microservices.",
            "Senior Backend Engineer | DataBridge (2015 - 2018): Developed database-heavy services with Python, Node.js, and SQL.",
        ],
        "education": "M.S. in Computer Science, Institute of Technology, 2015.",
    },
    {
        "id": "resume_15",
        "name": "Chloe Bennett",
        "email": "chloe.bennett@example.com",
        "phone": "555-0115",
        "format": "txt",
        "role": "Junior Backend Developer",
        "experience_years": 1.0,
        "tricky_case": "Minimalist plain text ASCII resume format",
        "summary": "Junior Backend Developer with 1 year experience building Python REST APIs with Flask and managing SQL databases.",
        "skills": ["Python", "Flask", "REST APIs", "SQL", "PostgreSQL", "Git", "Docker"],
        "experience": [
            "Junior Backend Developer | SimpleCloud (2023 - Present): Wrote modular REST API endpoints in Python with Flask. Handled SQL schema migrations and Git repositories."
        ],
        "education": "B.S. in Information Systems, City University, 2023.",
    },
    {
        "id": "resume_16",
        "name": "Gabriel Santos",
        "email": "gabriel.santos@example.com",
        "phone": "555-0116",
        "format": "pdf",
        "role": "Backend Engineer (Career Changer)",
        "experience_years": 3.0,
        "tricky_case": "Career changer: transitioned from QA Automation to Python Backend",
        "summary": "Software engineer with 3 years total experience, having transitioned from QA automation into full backend API development.",
        "skills": ["Python", "FastAPI", "SQL", "Docker", "Git", "REST APIs", "PostgreSQL"],
        "experience": [
            "Backend Engineer | FinTech Core (2022 - Present): Developed Python FastAPI services and connected relational PostgreSQL databases with Docker.",
            "QA Automation Engineer | QualityFirst (2021 - 2022): Built automated test scripts using Python and Git.",
        ],
        "education": "B.S. in Electrical Engineering, Federal University, 2021.",
    },
    # 17-22: Data Analyst Profiles
    {
        "id": "resume_17",
        "name": "Hannah Abbott",
        "email": "hannah.abbott@example.com",
        "phone": "555-0117",
        "format": "pdf",
        "role": "Senior Data Analyst",
        "experience_years": 6.0,
        "tricky_case": "Senior Data Analyst with advanced SQL, Power BI, Tableau, and statistical reporting",
        "summary": "Senior Data Analyst with 6 years experience translating enterprise relational data into actionable Power BI and Tableau dashboards.",
        "skills": ["SQL", "Power BI", "Tableau", "Excel", "Statistics", "Reporting", "PostgreSQL"],
        "experience": [
            "Senior Data Analyst | Retail Insights (2020 - Present): Designed executive KPI dashboards in Power BI and Tableau. Authored advanced SQL window functions across PostgreSQL databases.",
            "Business Data Analyst | MarketTrends (2018 - 2020): Performed statistical cohort analysis and automated financial Excel reporting.",
        ],
        "education": "B.S. in Economics & Business Analytics, State University, 2018.",
    },
    {
        "id": "resume_18",
        "name": "Liam Murphy",
        "email": "liam.murphy@example.com",
        "phone": "555-0118",
        "format": "pdf",
        "role": "Data Analyst",
        "experience_years": 3.0,
        "tricky_case": "Strong SQL, Excel, and Tableau dashboarding",
        "summary": "Data Analyst with 3 years background generating statistical reporting and business intelligence with Tableau and SQL.",
        "skills": ["SQL", "Tableau", "Excel", "Reporting", "Statistics", "MySQL"],
        "experience": [
            "Data Analyst | Global Logistics (2021 - Present): Built operational Tableau dashboards. Extracted complex relational data via SQL and created advanced Excel modeling worksheets."
        ],
        "education": "B.S. in Information Systems, Coastal University, 2021.",
    },
    {
        "id": "resume_19",
        "name": "Sophia Zhang",
        "email": "sophia.zhang@example.com",
        "phone": "555-0119",
        "format": "docx",
        "role": "Junior Data Analyst",
        "experience_years": 2.0,
        "tricky_case": "Junior Analyst with Power BI and Excel emphasis",
        "summary": "Junior Analyst with 2 years experience supporting corporate reporting via Power BI, SQL, and Excel spreadsheet modeling.",
        "skills": ["Power BI", "Excel", "SQL", "Reporting", "Statistics"],
        "experience": [
            "Junior Analyst | Horizon Health (2022 - Present): Maintained clinical performance dashboards in Power BI. Queried SQL databases and produced weekly Excel variance summaries."
        ],
        "education": "B.A. in Mathematics, Riverdale College, 2022.",
    },
    {
        "id": "resume_20",
        "name": "Noah Taylor",
        "email": "noah.taylor@example.com",
        "phone": "555-0120",
        "format": "pdf",
        "role": "Graduate Analyst",
        "experience_years": 0.0,
        "tricky_case": "Fresher with business coursework in Excel and Tableau but 0 industry years",
        "summary": "Eager graduate with strong educational background in statistical analysis, Excel pivot tables, and Tableau visualizations.",
        "skills": ["Excel", "Tableau", "SQL", "Statistics", "Reporting"],
        "experience": [
            "University Research Project (2023 - 2024): Conducted survey variance analysis using advanced Microsoft Excel and created Tableau dashboard stories.",
            "Analytics Intern | Community Bank (Summer 2023): Formulated basic SQL queries to reconcile transactional ledgers.",
        ],
        "education": "B.S. in Finance & Analytics, Northern College, 2024.",
    },
    {
        "id": "resume_21",
        "name": "Zara Qureshi",
        "email": "zara.qureshi@example.com",
        "phone": "555-0121",
        "format": "pdf",
        "role": "Data & Reporting Analyst",
        "experience_years": 4.0,
        "tricky_case": "Narrative paragraph layout: describes SQL and BI dashboarding in continuous prose",
        "summary": "For the past four years at Prime Metrics, I have served as the principal analytical bridge between business leaders and data systems. I specialize in crafting complex SQL queries to extract raw operational tables from SQL databases. I translate these extracts into dynamic visual dashboards in Power BI and Tableau, incorporating statistical dispersion metrics and variance tracking. My reporting workflows in Microsoft Excel utilize pivot tables and lookup formulas to deliver weekly executive updates.",
        "skills": [],
        "experience": [
            "Data Analyst | Prime Metrics (2020 - Present): Synthesized multi-source data utilizing SQL, published automated Power BI dashboards, and delivered statistical summaries."
        ],
        "education": "B.S. in Business Administration, Metro State, 2020.",
    },
    {
        "id": "resume_22",
        "name": "Walter White Jr.",
        "email": "walter.wj@example.com",
        "phone": "555-0122",
        "format": "docx",
        "role": "Senior BI & Data Analyst",
        "experience_years": 8.0,
        "tricky_case": "Senior BI Analyst (8 yrs) with heavy SQL, Excel, and executive reporting",
        "summary": "Seasoned Business Intelligence professional with 8 years experience leading database reporting, SQL modeling, and Power BI deployments.",
        "skills": ["SQL", "Power BI", "Excel", "Reporting", "Statistics", "PostgreSQL", "Tableau"],
        "experience": [
            "Lead BI Analyst | OmniCorp (2019 - Present): Architected enterprise Power BI reporting suites and standardized SQL analytical views across PostgreSQL warehouses.",
            "Data Analyst | Strategic Insights (2016 - 2019): Maintained complex Excel financial models and built Tableau performance dashboards.",
        ],
        "education": "B.S. in Computer Information Systems, Summit University, 2016.",
    },
    # 23-26: Frontend & Other Tech Overlaps
    {
        "id": "resume_23",
        "name": "Lucas Silva",
        "email": "lucas.silva@example.com",
        "phone": "555-0123",
        "format": "pdf",
        "role": "Frontend Developer",
        "experience_years": 3.0,
        "tricky_case": "Frontend dev with React, TypeScript, Node.js (partial overlap with Backend JD)",
        "summary": "Frontend Developer with 3 years building responsive web interfaces in React and TypeScript with node.js and Git.",
        "skills": ["React", "TypeScript", "JavaScript", "node.js", "HTML", "CSS", "Git"],
        "experience": [
            "Frontend Developer | PixelCraft (2021 - Present): Developed user-facing SPAs with React and TypeScript. Interfaced with backend REST APIs and used Git for collaboration."
        ],
        "education": "B.S. in Web Development, Oceanview Institute, 2021.",
    },
    {
        "id": "resume_24",
        "name": "Maya Lin",
        "email": "maya.lin@example.com",
        "phone": "555-0124",
        "format": "pdf",
        "role": "Senior Frontend Engineer",
        "experience_years": 5.0,
        "tricky_case": "Senior Frontend with Vue.js and JS (partial overlap with Backend)",
        "summary": "Senior Frontend Engineer with 5 years experience creating design systems and modern web applications in Vue.js and JavaScript.",
        "skills": ["Vue.js", "JavaScript", "HTML", "CSS", "Git", "node.js"],
        "experience": [
            "Senior Frontend Engineer | AppDesign Co (2019 - Present): Architected front-end applications in Vue.js and node.js tooling. Collaborated with backend API teams."
        ],
        "education": "B.A. in Digital Arts & CS, Valley College, 2019.",
    },
    {
        "id": "resume_25",
        "name": "Oliver Twist",
        "email": "oliver.twist@example.com",
        "phone": "555-0125",
        "format": "docx",
        "role": "Full Stack Developer",
        "experience_years": 2.0,
        "tricky_case": "Full stack with React + Python/FastAPI (partial overlap with DS & Backend)",
        "summary": "Full Stack developer with 2 years experience building React frontends and Python FastAPI backends with SQL databases.",
        "skills": ["Python", "FastAPI", "React", "JavaScript", "SQL", "PostgreSQL", "Git"],
        "experience": [
            "Full Stack Developer | NexaWeb (2022 - Present): Built full-stack web applications connecting React frontends with Python FastAPI backend services and PostgreSQL databases."
        ],
        "education": "B.S. in Computer Science, Lakeside University, 2022.",
    },
    {
        "id": "resume_26",
        "name": "Isabella Rossi",
        "email": "isabella.rossi@example.com",
        "phone": "555-0126",
        "format": "txt",
        "role": "UI/UX Designer",
        "experience_years": 3.0,
        "tricky_case": "Plain text UI/UX Designer with Figma and CSS (slight tech overlap)",
        "summary": "UI/UX Designer with 3 years experience creating user journeys, wireframes in Figma, and styling with HTML/CSS.",
        "skills": ["Figma", "UI/UX", "Wireframing", "HTML", "CSS", "User Research"],
        "experience": [
            "UI/UX Designer | CreativeStudio (2021 - Present): Conducted user research, produced Figma prototypes, and wrote clean HTML/CSS stylesheets."
        ],
        "education": "B.Des in Interaction Design, Design Academy, 2021.",
    },
    # 27-30: Pure Mismatches
    {
        "id": "resume_27",
        "name": "Patricia Hernandez",
        "email": "patricia.h@example.com",
        "phone": "555-0127",
        "format": "pdf",
        "role": "HR Manager",
        "experience_years": 5.0,
        "tricky_case": "Pure mismatch: Human Resources and Talent Acquisition",
        "summary": "Human Resources professional with 5 years experience managing employee onboarding, payroll, benefits, and corporate recruiting.",
        "skills": [
            "Talent Acquisition",
            "Employee Relations",
            "Onboarding",
            "Payroll",
            "HRIS",
            "Performance Management",
        ],
        "experience": [
            "HR Manager | Apex Logistics (2019 - Present): Oversaw talent acquisition lifecycles, structured employee retention programs, and managed payroll processing."
        ],
        "education": "B.A. in Human Resources Management, State University, 2019.",
    },
    {
        "id": "resume_28",
        "name": "Bradley Cooper",
        "email": "bradley.c@example.com",
        "phone": "555-0128",
        "format": "pdf",
        "role": "Digital Marketing Specialist",
        "experience_years": 3.0,
        "tricky_case": "Pure mismatch: SEO, Content Marketing, and Social Media",
        "summary": "Digital Marketer with 3 years background executing SEO strategies, PPC campaigns on Google Ads, and social media brand growth.",
        "skills": [
            "SEO",
            "Google Ads",
            "Content Marketing",
            "Copywriting",
            "Social Media",
            "Email Marketing",
        ],
        "experience": [
            "Digital Marketer | GrowthAgency (2021 - Present): Managed Google Ads campaigns, optimized website organic SEO keyword rankings, and created marketing content."
        ],
        "education": "B.A. in Marketing and Communications, City College, 2021.",
    },
    {
        "id": "resume_29",
        "name": "Arthur Pendelton",
        "email": "arthur.p@example.com",
        "phone": "555-0129",
        "format": "docx",
        "role": "Sales Account Executive",
        "experience_years": 6.0,
        "tricky_case": "Pure mismatch: Enterprise B2B Sales and Contract Negotiation",
        "summary": "Sales Executive with 6 years experience closing enterprise software contracts, managing CRM pipelines, and exceeding revenue targets.",
        "skills": [
            "B2B Sales",
            "Lead Generation",
            "Contract Negotiation",
            "CRM",
            "Salesforce",
            "Client Retention",
        ],
        "experience": [
            "Account Executive | CloudSaaS Sales (2018 - Present): Exceeded annual sales quota by 125%, generated qualified inbound leads, and closed enterprise deals in Salesforce."
        ],
        "education": "B.S. in Business Administration, Coastal College, 2018.",
    },
    {
        "id": "resume_30",
        "name": "Eleanor Vance",
        "email": "eleanor.v@example.com",
        "phone": "555-0130",
        "format": "pdf",
        "role": "High School Science Teacher",
        "experience_years": 8.0,
        "tricky_case": "Pure mismatch: Secondary Education and Physics Instruction",
        "summary": "Dedicated high school physics and general science educator with 8 years of classroom teaching and curriculum planning experience.",
        "skills": [
            "Curriculum Development",
            "Classroom Management",
            "Lesson Planning",
            "Physics Instruction",
            "Student Mentorship",
        ],
        "experience": [
            "High School Teacher | West Hills High (2016 - Present): Taught AP Physics and environmental science, developed laboratory experiments, and graded coursework."
        ],
        "education": "M.Ed. in Secondary Education, Teachers College, 2016.",
    },
]


def generate_txt_resume(profile: Dict[str, Any], output_path: Path) -> None:
    """Generate a clean plain text resume file."""
    lines = [
        f"{profile['name']}",
        f"Email: {profile['email']} | Phone: {profile['phone']}",
        f"Target Role: {profile['role']}",
        "-" * 60,
        "PROFESSIONAL SUMMARY",
        profile["summary"],
        "",
    ]
    if profile["skills"]:
        lines.extend(
            [
                "TECHNICAL SKILLS",
                ", ".join(profile["skills"]),
                "",
            ]
        )
    lines.extend(
        [
            "PROFESSIONAL EXPERIENCE",
            *profile["experience"],
            "",
            "EDUCATION",
            profile["education"],
        ]
    )
    output_path.write_text("\n".join(lines), encoding="utf-8")


def generate_docx_resume(profile: Dict[str, Any], output_path: Path) -> None:
    """Generate a structured DOCX resume using python-docx."""
    doc = Document()
    doc.add_heading(profile["name"], level=0)
    contact_p = doc.add_paragraph()
    contact_p.add_run(
        f"Email: {profile['email']} | Phone: {profile['phone']}\nRole: {profile['role']}"
    )

    doc.add_heading("Professional Summary", level=1)
    doc.add_paragraph(profile["summary"])

    if profile["skills"]:
        doc.add_heading("Technical Skills", level=1)
        doc.add_paragraph(", ".join(profile["skills"]))

    doc.add_heading("Professional Experience", level=1)
    for exp in profile["experience"]:
        doc.add_paragraph(exp, style="List Bullet")

    doc.add_heading("Education", level=1)
    doc.add_paragraph(profile["education"])

    doc.save(str(output_path))


def generate_pdf_resume(profile: Dict[str, Any], output_path: Path) -> None:
    """Generate a clean PDF resume using reportlab."""
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )
    styles = getSampleStyleSheet()
    normal = styles["Normal"]
    title_style = ParagraphStyle(
        "ResumeTitle",
        parent=styles["Heading1"],
        fontSize=16,
        leading=18,
        textColor=colors.HexColor("#1A365D"),
        spaceAfter=4,
    )
    h2_style = ParagraphStyle(
        "ResumeH2",
        parent=styles["Heading2"],
        fontSize=12,
        leading=14,
        textColor=colors.HexColor("#2B6CB0"),
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "ResumeBody",
        parent=normal,
        fontSize=10,
        leading=13,
        spaceAfter=4,
    )

    story = [
        Paragraph(f"<b>{profile['name']}</b>", title_style),
        Paragraph(
            f"Email: {profile['email']} | Phone: {profile['phone']} | Role: {profile['role']}",
            body_style,
        ),
        Spacer(1, 6),
        Paragraph("<b>Professional Summary</b>", h2_style),
        Paragraph(profile["summary"], body_style),
        Spacer(1, 4),
    ]

    if profile["skills"]:
        story.extend(
            [
                Paragraph("<b>Technical Skills</b>", h2_style),
                Paragraph(", ".join(profile["skills"]), body_style),
                Spacer(1, 4),
            ]
        )

    story.append(Paragraph("<b>Professional Experience</b>", h2_style))
    for exp in profile["experience"]:
        story.append(Paragraph(f"• {exp}", body_style))
        story.append(Spacer(1, 2))

    story.extend(
        [
            Spacer(1, 4),
            Paragraph("<b>Education</b>", h2_style),
            Paragraph(profile["education"], body_style),
        ]
    )

    doc.build(story)


def main() -> None:
    """Execute generation of all 30 resumes into data/raw/."""
    raw_dir = Path("data/raw")
    raw_dir.mkdir(parents=True, exist_ok=True)
    scripts_dir = Path("scripts")
    scripts_dir.mkdir(parents=True, exist_ok=True)

    manifest: List[Dict[str, Any]] = []

    for profile in PROFILES:
        fmt = profile["format"]
        filename = f"{profile['id']}.{fmt}"
        file_path = raw_dir / filename

        if fmt == "pdf":
            generate_pdf_resume(profile, file_path)
        elif fmt == "docx":
            generate_docx_resume(profile, file_path)
        elif fmt == "txt":
            generate_txt_resume(profile, file_path)
        else:
            raise ValueError(f"Unsupported format: {fmt}")

        manifest.append(
            {
                "id": profile["id"],
                "filename": filename,
                "format": fmt,
                "intended_role": profile["role"],
                "experience_years": profile["experience_years"],
                "tricky_case": profile["tricky_case"],
            }
        )

    # Save manifest into scripts/ (isolated from data/labeled/ to maintain double-blind labeling)
    manifest_path = scripts_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Successfully generated 30 synthetic resumes in '{raw_dir}'")
    print(f"Recorded generation manifest in '{manifest_path}'")


if __name__ == "__main__":
    main()
