from pathlib import Path
import joblib


class Predictor:
    def __init__(self, model_path):
        self.model_path = Path(model_path)
        self.model = None

    def load(self):
        if not self.model_path.exists():
            return False
        self.model = joblib.load(self.model_path)
        return True

    def predict(self, text, uncertain_threshold=0.65):
        if self.model is None:
            raise RuntimeError("ML model is not trained. Run python train_model.py.")
        probabilities = self.model.predict_proba([text])[0]
        labels = list(self.model.classes_)
        index = int(probabilities.argmax())
        confidence = float(probabilities[index])
        label = str(labels[index]).upper()
        if confidence < uncertain_threshold:
            return "UNCERTAIN", confidence, "The model's confidence is below the verification threshold."
        if label == "FAKE":
            return "FAKE", confidence, "Language patterns in the article resemble examples labelled fake in the training dataset."
        return "REAL", confidence, "Language patterns in the article resemble examples labelled real in the training dataset."

