from utils.preprocessing import clean_text
from utils.prediction import Predictor


def test_clean_text():
    assert clean_text("Hello, WORLD! https://example.com") == "hello world"


def test_predictor_loads_trained_model():
    predictor = Predictor("models/fake_news_model.joblib")
    assert predictor.load()
    prediction, confidence, explanation = predictor.predict(
        "Government officials released a detailed statement with verified statistics and published records.",
        0.65,
    )
    assert prediction in {"REAL", "FAKE", "UNCERTAIN"}
    assert 0 <= confidence <= 1
    assert explanation
