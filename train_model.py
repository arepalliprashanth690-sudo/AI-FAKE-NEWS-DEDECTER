import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

from utils.preprocessing import clean_text


ROOT = Path(__file__).resolve().parent
DEFAULT_DATA = ROOT / "dataset" / "fake_and_real_news_dataset.csv"
MODEL_DIR = ROOT / "models"


def load_dataset(path):
    frame = pd.read_csv(path)
    columns = {column.lower(): column for column in frame.columns}
    text_column = next((columns[name] for name in ("text", "article", "content") if name in columns), None)
    label_column = next((columns[name] for name in ("label", "category", "class") if name in columns), None)
    if not text_column or not label_column:
        raise ValueError("Dataset must contain text/article/content and label/category/class columns.")
    frame["clean_text"] = frame[text_column].fillna("").astype(str).map(clean_text)
    frame["label"] = frame[label_column].fillna("").astype(str).str.upper()
    frame = frame[frame["label"].isin(("REAL", "FAKE"))]
    frame = frame[frame["clean_text"].str.len() >= 30]
    if frame["label"].nunique() < 2:
        raise ValueError("Dataset must contain both REAL and FAKE labels.")
    return frame


def train(path, output, compare_nb):
    frame = load_dataset(path)
    x_train, x_test, y_train, y_test = train_test_split(
        frame["clean_text"], frame["label"], test_size=0.2, random_state=42, stratify=frame["label"]
    )
    models = {
        "logistic_regression": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=50000, ngram_range=(1, 2), stop_words="english")),
            ("classifier", LogisticRegression(max_iter=1000)),
        ]),
        "naive_bayes": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=50000, ngram_range=(1, 2), stop_words="english")),
            ("classifier", MultinomialNB()),
        ]),
    }
    results = {}
    for name, model in models.items():
        model.fit(x_train, y_train)
        predicted = model.predict(x_test)
        results[name] = {
            "accuracy": float(accuracy_score(y_test, predicted)),
            "classification_report": classification_report(y_test, predicted, output_dict=True),
            "confusion_matrix": confusion_matrix(y_test, predicted, labels=["FAKE", "REAL"]).tolist(),
        }
    selected = "logistic_regression"
    joblib.dump(models[selected], output)
    report = {"dataset_rows": len(frame), "test_size": len(y_test), "models": results, "selected_model": selected}
    report_path = output.with_suffix(".metrics.json")
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default=str(DEFAULT_DATA))
    parser.add_argument("--output", default=str(MODEL_DIR / "fake_news_model.joblib"))
    parser.add_argument("--compare-nb", action="store_true")
    args = parser.parse_args()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    train(args.dataset, output, args.compare_nb)

