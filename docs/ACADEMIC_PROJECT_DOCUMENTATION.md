# AI Fake News Detector — Academic Project Documentation

## Abstract

AI Fake News Detector is a Flask-based academic web application that accepts
news text or public HTML article URLs and predicts REAL, FAKE or UNCERTAIN
using TF-IDF features and Logistic Regression. It includes secure authentication,
SQLite history, responsive Bootstrap pages and evaluation outputs. Predictions
are probabilistic indicators and are explicitly not guaranteed facts.

## 1. Introduction

The project addresses the growing volume of misleading online content by
providing a transparent educational tool for language-pattern analysis.

## 2. Problem Statement

Manual verification is time-consuming and users may encounter article text
without context or evidence. The system assists initial screening but does not
replace professional fact-checking.

## 3. Existing System

Traditional keyword searches and manual checking require expertise and time.
Existing automated systems vary in quality and may present probabilistic
scores as factual certainty.

## 4. Proposed System

The proposed system combines a responsive web interface, Flask backend,
SQLite storage and scikit-learn NLP classification. Low-confidence outputs are
labelled UNCERTAIN.

## 5. Objectives

- Collect and use genuine labelled text.
- Preprocess text for TF-IDF classification.
- Compare Logistic Regression and Naive Bayes.
- Report real measured metrics.
- Provide registration, login, history and administration.
- Communicate limitations and verification guidance.

## 6. Literature Survey

TF-IDF represents textual documents by term frequency weighted by inverse
document frequency. Logistic Regression learns a linear decision boundary
over these features. Naive Bayes provides a probabilistic baseline. Evaluation
uses held-out data to reduce training-set optimism.

## 7. System Requirements

### Hardware

- 8 GB RAM recommended
- Dual-core processor
- 1 GB free storage

### Software

- Windows 10/11 or supported server OS
- Python 3.12
- Flask, scikit-learn, pandas, joblib
- SQLite
- Modern browser

## 8. System Architecture

Browser → Flask routes/templates → preprocessing/TF-IDF → model → SQLite
history → browser result.

## 9. Data Flow

1. User submits text or URL.
2. Input is validated and URL text is extracted safely.
3. Text is cleaned.
4. TF-IDF transforms text.
5. Model predicts.
6. Low confidence becomes UNCERTAIN.
7. Prediction is stored and rendered.

## 10. Use Case

Guest: view home, about and contact. Registered user: register, login, detect,
view history, export/copy result and submit feedback. Administrator: view users,
detections and feedback.

## 11. ER Diagram

USERS (1) — (M) NEWS_DETECTION_HISTORY. USERS (1) — (M) FEEDBACK.
Key fields: users.id, history.user_id, feedback.user_id.

## 12. Algorithm

1. Validate input.
2. Clean HTML, symbols and URLs.
3. Fit TF-IDF and classifier on labelled training data.
4. Split data stratified 80/20.
5. Evaluate both models.
6. Save the selected model.
7. Predict label and probability.
8. If probability is below 0.65, output UNCERTAIN.
9. Store and display result with a disclaimer.

## 13. Implementation

See `app.py`, `train_model.py`, `utils/preprocessing.py`,
`utils/prediction.py`, `database/schema.sql` and `templates/`.

## 14. Results

Run `python train_model.py` and read
`models/fake_news_model.metrics.json`. Values are generated from this
environment's dataset split and must not be copied without recording the
actual generated metrics.

## 15. Testing

Run `python -m pytest -q`. Testing covers authentication, validation, history,
text cleaning and model loading.

## 16. Advantages

- Full-stack and responsive.
- Local SQLite database.
- Secure password hashing.
- Transparent confidence threshold.
- Measured model comparison.

## 17. Limitations

- Language patterns do not prove truth.
- Dataset and topic bias may affect generalisation.
- URL extraction cannot handle every protected or JavaScript-rendered page.
- SQLite is unsuitable for large concurrent production workloads.

## 18. Future Scope

- Citation-aware verification.
- Multilingual support.
- Scheduled model retraining.
- Managed database and distributed deployment.
- Explainable top-term evidence.

## 19. Conclusion

The project demonstrates an end-to-end fake-news screening pipeline and
emphasises responsible use.

## 20. References

- George McIntire fake real news dataset:
  https://github.com/GeorgeMcIntire/fake_real_news_dataset
- Flask documentation: https://flask.palletsprojects.com/
- scikit-learn documentation: https://scikit-learn.org/
- Bootstrap documentation: https://getbootstrap.com/
