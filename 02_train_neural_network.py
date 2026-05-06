# 02_train_neural_network.py
# تدريب Neural Network للتوقع بين المنتخبات المتأهلة لكأس العالم 2026

import joblib
import pandas as pd
from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

CLEANED_FILE = "cleaned_matches_2026.csv"
TEAM_FEATURES_FILE = "team_features_2026.csv"
MODEL_FILE = "worldcup_2026_nn_model.pkl"

LABELS = {
    0: "Away team wins ",
    1: "Draw",
    2: "Home team wins",
}


def make_one_hot_encoder():
    """يدعم نسخ scikit-learn القديمة والجديدة."""
    try:
        return OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    except TypeError:
        return OneHotEncoder(handle_unknown="ignore", sparse=False)


def build_model():
    numeric_features = [
        "neutral", "home_rank", "away_rank", "home_points", "away_points", "rank_diff", "points_diff", "year", "month"
    ]
    categorical_features = ["home_team", "away_team", "tournament"]

    preprocess = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), numeric_features),
            ("cat", make_one_hot_encoder(), categorical_features),
        ]
    )

    nn = MLPClassifier(
        hidden_layer_sizes=(128, 64, 32),
        activation="relu",
        solver="adam",
        alpha=0.001,
        learning_rate_init=0.001,
        max_iter=500,
        random_state=42,
        early_stopping=True,
        validation_fraction=0.15,
        n_iter_no_change=20,
    )

    return Pipeline([
        ("preprocess", preprocess),
        ("model", nn),
    ])


def train():
    if not Path(CLEANED_FILE).exists():
        raise FileNotFoundError("Run 01_clean_data.py first to create cleaned_matches_2026.csv")

    df = pd.read_csv(CLEANED_FILE)
    df["neutral"] = df["neutral"].astype(bool).astype(int)

    feature_cols = [
        "home_team", "away_team", "tournament", "neutral", "home_rank", "away_rank", "home_points", "away_points",
        "rank_diff", "points_diff", "year", "month"
    ]
    X = df[feature_cols]
    y = df["result"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = build_model()
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    acc = accuracy_score(y_test, preds)

    print("Accuracy:", round(acc, 4))
    print("\nClassification report:")
    print(classification_report(y_test, preds, target_names=[LABELS[i] for i in [0, 1, 2]]))
    print("Confusion matrix:")
    print(confusion_matrix(y_test, preds))

    joblib.dump(model, MODEL_FILE)
    print(f"\nSaved model: {MODEL_FILE}")

    return model


def predict_match(home_team, away_team, neutral=True, tournament="FIFA World Cup", year=2026, month=6):
    if not Path(MODEL_FILE).exists():
        raise FileNotFoundError("Train the model first by running this script once.")
    if not Path(TEAM_FEATURES_FILE).exists():
        raise FileNotFoundError("Run 01_clean_data.py first to create team_features_2026.csv")

    model = joblib.load(MODEL_FILE)
    teams = pd.read_csv(TEAM_FEATURES_FILE)

    home = teams[teams["team"] == home_team]
    away = teams[teams["team"] == away_team]

    if home.empty:
        raise ValueError(f"Team not found in qualified/ranking list: {home_team}")
    if away.empty:
        raise ValueError(f"Team not found in qualified/ranking list: {away_team}")

    home_rank = float(home.iloc[0]["rank"])
    away_rank = float(away.iloc[0]["rank"])
    home_points = float(home.iloc[0]["points"])
    away_points = float(away.iloc[0]["points"])

    row = pd.DataFrame([{
        "home_team": home_team,
        "away_team": away_team,
        "tournament": tournament,
        "neutral": int(bool(neutral)),
        "home_rank": home_rank,
        "away_rank": away_rank,
        "home_points": home_points,
        "away_points": away_points,
        "rank_diff": home_rank - away_rank,
        "points_diff": home_points - away_points,
        "year": year,
        "month": month,
    }])

    pred = int(model.predict(row)[0])
    probs = model.predict_proba(row)[0]

    print("\nPrediction:", LABELS[pred])
    print("Probabilities:")
    for class_id, prob in zip(model.classes_, probs):
        print(f"- {LABELS[int(class_id)]}: {prob:.2%}")


if __name__ == "__main__":
    # أول مرة: درّب واحفظ المودل
    train()

    print("\n--- Try a prediction ---")
    home = input("Enter first team name exactly Argentina: ").strip()
    away = input("Enter second team name exactly France: ").strip()
    predict_match(home, away, neutral=True)
