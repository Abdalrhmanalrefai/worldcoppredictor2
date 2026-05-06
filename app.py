from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
from pathlib import Path
import pandas as pd
import joblib


app = Flask(__name__)
CORS(app)

MODEL_FILE = "worldcup_2026_nn_model.pkl"
TEAM_FEATURES_FILE = "team_features_2026.csv"

MODEL = None
TEAMS_DF = None

LABELS = {
    0: "Away team wins",
    1: "Draw",
    2: "Home team wins"
}

ALIASES = {
    "USA": "United States",
    "United States of America": "United States",
    "Korea Republic": "South Korea",
    "Republic of Korea": "South Korea",
    "IR Iran": "Iran",
    "Türkiye": "Turkey",
    "Turkiye": "Turkey",
    "Czechia": "Czech Republic",
    "Congo DR": "DR Congo",
    "Cabo Verde": "Cape Verde",
    "Cote d'Ivoire": "Ivory Coast",
    "Côte d'Ivoire": "Ivory Coast",
    "Bosnia&Herz": "Bosnia and Herzegovina",
    "Bosnia & Herzegovina": "Bosnia and Herzegovina",
    "Bosnia-Herzegovina": "Bosnia and Herzegovina",
    "Curacao": "Curaçao"
}


def normalize_team_name(name):
    if name is None:
        return None

    name = str(name).strip()
    return ALIASES.get(name, name)


def load_resources():
    global MODEL, TEAMS_DF

    if not Path(MODEL_FILE).exists():
        raise FileNotFoundError(f"Model file not found: {MODEL_FILE}")

    if not Path(TEAM_FEATURES_FILE).exists():
        raise FileNotFoundError(f"Team features file not found: {TEAM_FEATURES_FILE}")

    MODEL = joblib.load(MODEL_FILE)
    TEAMS_DF = pd.read_csv(TEAM_FEATURES_FILE)

    required_columns = {"team", "rank", "points"}
    missing_columns = required_columns - set(TEAMS_DF.columns)

    if missing_columns:
        raise ValueError(f"Missing columns in {TEAM_FEATURES_FILE}: {missing_columns}")


def get_team_row(team_name):
    normalized_name = normalize_team_name(team_name)
    row = TEAMS_DF[TEAMS_DF["team"] == normalized_name]

    if row.empty:
        return None, normalized_name

    return row.iloc[0], normalized_name


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "model_loaded": MODEL is not None,
        "teams_loaded": TEAMS_DF is not None
    })


@app.route("/api/teams")
def teams():
    teams_list = (
        TEAMS_DF[["team", "rank", "points"]]
        .sort_values("team")
        .to_dict(orient="records")
    )

    return jsonify({
        "count": len(teams_list),
        "teams": teams_list
    })


@app.route("/api/predict", methods=["POST"])
def predict():
    data = request.get_json(silent=True) or {}

    home_team_input = data.get("home_team")
    away_team_input = data.get("away_team")
    tournament = data.get("tournament", "FIFA World Cup")
    neutral = bool(data.get("neutral", True))
    year = int(data.get("year", 2026))
    month = int(data.get("month", 6))

    if not home_team_input or not away_team_input:
        return jsonify({
            "success": False,
            "message": "home_team and away_team are required."
        }), 400

    home_row, home_team = get_team_row(home_team_input)
    away_row, away_team = get_team_row(away_team_input)

    if home_row is None:
        return jsonify({
            "success": False,
            "message": f"Home team not found: {home_team_input}"
        }), 404

    if away_row is None:
        return jsonify({
            "success": False,
            "message": f"Away team not found: {away_team_input}"
        }), 404

    if home_team == away_team:
        return jsonify({
            "success": False,
            "message": "Choose two different teams."
        }), 400

    home_rank = float(home_row["rank"])
    away_rank = float(away_row["rank"])
    home_points = float(home_row["points"])
    away_points = float(away_row["points"])

    match_row = pd.DataFrame([
        {
            "home_team": home_team,
            "away_team": away_team,
            "tournament": tournament,
            "neutral": int(neutral),
            "home_rank": home_rank,
            "away_rank": away_rank,
            "home_points": home_points,
            "away_points": away_points,
            "rank_diff": home_rank - away_rank,
            "points_diff": home_points - away_points,
            "year": year,
            "month": month
        }
    ])

    prediction_code = int(MODEL.predict(match_row)[0])
    probabilities_raw = MODEL.predict_proba(match_row)[0]

    probabilities = {}
    for class_id, probability in zip(MODEL.classes_, probabilities_raw):
        label = LABELS[int(class_id)]
        probabilities[label] = round(float(probability) * 100, 2)

    predicted_label = LABELS[prediction_code]

    if prediction_code == 2:
        winner = home_team
    elif prediction_code == 0:
        winner = away_team
    else:
        winner = "Draw"

    return jsonify({
        "success": True,
        "home_team": home_team,
        "away_team": away_team,
        "prediction_code": prediction_code,
        "prediction": predicted_label,
        "winner": winner,
        "probabilities": probabilities,
        "features": {
            "home_rank": home_rank,
            "away_rank": away_rank,
            "home_points": home_points,
            "away_points": away_points,
            "rank_diff": home_rank - away_rank,
            "points_diff": home_points - away_points,
            "neutral": neutral,
            "year": year,
            "month": month
        }
    })


if __name__ == "__main__":
    load_resources()
    app.run(debug=True, host="127.0.0.1", port=5000)