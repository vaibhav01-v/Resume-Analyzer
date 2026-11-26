# Anonymization and Synthetic Data Guidelines (docs/ANONYMIZATION.md)

## 1. Ethical Mandate & Synthetic Origin
All candidate resumes in this repository (`data/raw/`) are **100% synthetically generated** for educational and academic evaluation purposes. No real personal data, private corporate information, or proprietary resumes are collected, processed, or committed to this repository.

## 2. PII Rules for Synthetic Data Generation
All generated records adhere strictly to standard anonymization patterns:
- **Names**: Purely synthetic names drawn from diverse, fictionalized name sets.
- **Email Addresses**: Must use RFC 2606 reserved domains only (`@example.com`, `@example.org`, `@example.net`). Never use live public or institutional email domains.
- **Phone Numbers**: Must use fictional telephone number blocks (`555-0100` through `555-0199` format).
- **Locations**: Generic cities and states or marked as `Remote / Fictional City`.
- **Companies & Employers**: Fictional company names (e.g., `TechCorp Fictional`, `DataNova Labs`, `Acme Analytics`, `Global Solutions Synthetic`).

## 3. Explicitly Forbidden Fields
To prevent demographic, socio-economic, and unconscious human bias, the dataset strictly **forbids and excludes**:
1. Candidate photographs / headshots.
2. Date of birth, age, or age indicators.
3. Gender, pronouns, or marital / family status.
4. Nationality, citizenship, visa status, or ethnicity.
5. Exact street addresses, postal codes, or government identification numbers (SSN, Aadhaar, Passport, National ID).

## 4. Screening Pipeline Masking Policy
During document preprocessing, the pipeline (`src/resume_screener/preprocessing/cleaner.py`) must actively scrub and disregard:
- Email patterns (`r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'`) $\rightarrow$ replaced with `[EMAIL]`.
- Phone patterns (`r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'`) $\rightarrow$ replaced with `[PHONE]`.
- Web URLs / LinkedIn profiles $\rightarrow$ replaced with `[URL]`.
- Candidate names (header blocks) $\rightarrow$ disregarded during feature extraction.

The scoring model evaluates candidates **strictly on job-relevant criteria**: technical skills, domain tools, qualifying tenure, and demonstrated project responsibilities.
