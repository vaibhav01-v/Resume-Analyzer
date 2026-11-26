# System Specification (docs/SPEC.md)

## 1. Overview
The **AI-Based Resume Screening System** is an explainable NLP tool to parse, evaluate, and rank candidate resumes against specific job descriptions (JDs).

## 2. Target Users
- **Primary**: College recruiters, HR screeners, and academic reviewers.
- **Role**: Assists decision-makers by highlighting top candidates and explaining the reasoning behind match scores.

## 3. System Inputs & Outputs
### Inputs:
1. **Candidate Resumes**: File formats `.pdf` and `.docx` containing synthetic/anonymized CV text.
2. **Job Description (JD)**: Text content containing required skills, preferred qualifications, and minimum years of experience.
3. **Configuration**: YAML configuration (`configs/config.yaml`) defining weights and thresholds.

### Outputs:
1. **Ranked Candidate List**: Candidates sorted descending by composite score $S \in [0.0, 1.0]$.
2. **Explainability Breakdown**:
   - Matched skills list
   - Missing required skills list
   - Estimated candidate experience (years) vs. required
   - Top distinguishing TF-IDF keywords
3. **Evaluation Metrics Report**: Precision@k, NDCG@k, and Spearman rank correlation when compared against benchmark human labels.

## 4. Mathematical Model & Scoring
The composite ranking score is defined as:
$$\text{Final Score} = w_1 \cdot S_{\text{tfidf}} + w_2 \cdot S_{\text{skill}} + w_3 \cdot S_{\text{exp}}$$

Where:
- $S_{\text{tfidf}} \in [0, 1]$: Cosine similarity of sublinear TF-IDF vectors (unigrams + bigrams) between candidate resume text and JD.
- $S_{\text{skill}} \in [0, 1]$: Jaccard or overlap ratio of detected candidate skills against required JD skills:
  $$S_{\text{skill}} = \frac{|\text{Candidate Skills} \cap \text{JD Skills}|}{|\text{JD Skills}|}$$
- $S_{\text{exp}} \in [0, 1]$: Experience suitability score:
  $$S_{\text{exp}} = \min\left(1.0, \frac{\text{Candidate Years}}{\text{Required Years}}\right)$$
- Weights constraint: $w_1 + w_2 + w_3 = 1.0$ (configured in `configs/config.yaml`).

## 5. Evaluation Metrics
- **Precision@k**: Proportion of the top-$k$ model-ranked resumes that are also deemed relevant by human ground truth.
- **NDCG@k (Normalized Discounted Cumulative Gain)**: Measures ranking quality accounting for candidate position with logarithmic discounting.
- **Spearman Rank Correlation**: Non-parametric measure of statistical dependence between model ranks and human ranks.

## 6. Success Metrics
- **Top-5 Precision (P@5)**: $\ge 0.80$ on synthetic benchmark dataset.
- **Spearman Correlation**: $\ge 0.70$ with ground-truth test rankings.
- **Explainability**: 100% of ranked candidates have an explicit match breakdown.
- **Performance**: Screening $\le 20$ resumes in $< 10$ seconds on CPU.

## 7. Out of Scope
- Direct integration with third-party ATS (Applicant Tracking Systems) in V1.
- Ingestion of non-English resumes.
- Deep Learning / Large Language Model fine-tuning (prioritizing transparency and explainability).
- Automated hire/reject actions without human-in-the-loop validation.
