# 01_clean_data.py
# تنظيف وتجهيز بيانات مباريات المنتخبات المتأهلة لكأس العالم 2026 فقط

import pandas as pd
import numpy as np
from pathlib import Path

RESULTS_FILE = "results.csv"
RANKING_FILE = "fifa_ranking.csv"
OUT_MATCHES = "cleaned_matches_2026.csv"
OUT_TEAMS = "team_features_2026.csv"

# المنتخبات الـ 48 المتأهلة لكأس العالم 2026
QUALIFIED_TEAMS = [
    "Canada", "Mexico", "United States",
    "Australia", "Iraq", "Iran", "Japan", "Jordan", "South Korea", "Qatar", "Saudi Arabia", "Uzbekistan",
    "Algeria", "Cape Verde", "DR Congo", "Egypt", "Ghana", "Ivory Coast", "Morocco", "Senegal", "South Africa", "Tunisia",
    "Argentina", "Brazil", "Colombia", "Ecuador", "Paraguay", "Uruguay",
    "New Zealand",
    "Haiti", "Curaçao", "Panama",
    "Austria", "Belgium", "Bosnia and Herzegovina", "Croatia", "Czech Republic", "England", "France", "Germany",
    "Netherlands", "Norway", "Portugal", "Scotland", "Spain", "Sweden", "Switzerland", "Turkey"
]

ALIASES = {
    "USA": "United States",
    "United States of America": "United States",
    "USMNT": "United States",
    "Korea Republic": "South Korea",
    "Republic of Korea": "South Korea",
    "IR Iran": "Iran",
    "Türkiye": "Turkey",
    "Turkiye": "Turkey",
    "Czechia": "Czech Republic",
    "Congo DR": "DR Congo",
    "Democratic Republic of the Congo": "DR Congo",
    "Cabo Verde": "Cape Verde",
    "Côte d'Ivoire": "Ivory Coast",
    "Cote d'Ivoire": "Ivory Coast",
    "Ivory Coast": "Ivory Coast",
    "Bosnia & Herzegovina": "Bosnia and Herzegovina",
    "Bosnia-Herzegovina": "Bosnia and Herzegovina",
}


def normalize_team(name):
    """توحيد أسماء المنتخبات حتى تتطابق بين الملفات."""
    if pd.isna(name):
        return name
    name = str(name).strip()
    return ALIASES.get(name, name)


def read_csv_safely(path):
    """قراءة CSV حتى لو كان الترميز ليس UTF-8."""
    for enc in ["utf-8", "utf-8-sig", "latin1", "cp1252"]:
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Could not read {path}. Try saving it as UTF-8 CSV.")


def main():
    results_path = Path(RESULTS_FILE)
    ranking_path = Path(RANKING_FILE)

    if not results_path.exists():
        raise FileNotFoundError(f"Put {RESULTS_FILE} in the same folder as this script.")
    if not ranking_path.exists():
        raise FileNotFoundError(f"Put {RANKING_FILE} in the same folder as this script.")

    results = read_csv_safely(results_path)
    ranking = read_csv_safely(ranking_path)

    # تنظيف أسماء الأعمدة
    results.columns = results.columns.str.strip()
    ranking.columns = ranking.columns.str.strip()

    needed_results_cols = ["date", "home_team", "away_team", "home_score", "away_score", "tournament", "neutral"]
    needed_ranking_cols = ["Rank", "Team", "Points"]

    missing_results = [c for c in needed_results_cols if c not in results.columns]
    missing_ranking = [c for c in needed_ranking_cols if c not in ranking.columns]
    if missing_results:
        raise ValueError(f"Missing columns in results.csv: {missing_results}")
    if missing_ranking:
        raise ValueError(f"Missing columns in fifa_ranking.csv: {missing_ranking}")

    # تنظيف النتائج
    results = results[needed_results_cols].copy()
    results["date"] = pd.to_datetime(results["date"], errors="coerce")
    results["home_score"] = pd.to_numeric(results["home_score"], errors="coerce")
    results["away_score"] = pd.to_numeric(results["away_score"], errors="coerce")
    results["neutral"] = results["neutral"].astype(str).str.lower().isin(["true", "1", "yes"])

    results["home_team"] = results["home_team"].apply(normalize_team)
    results["away_team"] = results["away_team"].apply(normalize_team)

    # تنظيف التصنيف
    ranking = ranking[needed_ranking_cols].copy()
    ranking["Team"] = ranking["Team"].apply(normalize_team)
    ranking["Rank"] = pd.to_numeric(ranking["Rank"], errors="coerce")
    ranking["Points"] = pd.to_numeric(ranking["Points"], errors="coerce")

    # حذف التكرار، لو موجود، والاحتفاظ بأفضل Ranking لكل منتخب
    ranking = ranking.dropna(subset=["Team", "Rank", "Points"])
    ranking = ranking.sort_values("Rank").drop_duplicates("Team", keep="first")

    qualified_set = set(QUALIFIED_TEAMS)

    # فلترة مباريات المنتخبات المتأهلة فقط
    matches = results[
        results["home_team"].isin(qualified_set) & results["away_team"].isin(qualified_set)
    ].copy()

    matches = matches.dropna(subset=["date", "home_score", "away_score"])

    # الهدف: 2 فوز صاحب الأرض / الفريق الأول، 1 تعادل، 0 فوز الفريق الثاني
    matches["result"] = np.select(
        [matches["home_score"] > matches["away_score"], matches["home_score"] == matches["away_score"]],
        [2, 1],
        default=0,
    )
    matches["goal_diff"] = matches["home_score"] - matches["away_score"]

    # إضافة Rank و Points لكل فريق
    home_rank = ranking.rename(columns={"Team": "home_team", "Rank": "home_rank", "Points": "home_points"})
    away_rank = ranking.rename(columns={"Team": "away_team", "Rank": "away_rank", "Points": "away_points"})

    matches = matches.merge(home_rank, on="home_team", how="left")
    matches = matches.merge(away_rank, on="away_team", how="left")

    # حذف المباريات التي لا يوجد لها Ranking للطرفين
    matches = matches.dropna(subset=["home_rank", "away_rank", "home_points", "away_points"])

    matches["rank_diff"] = matches["home_rank"] - matches["away_rank"]
    matches["points_diff"] = matches["home_points"] - matches["away_points"]
    matches["year"] = matches["date"].dt.year
    matches["month"] = matches["date"].dt.month

    # ملف خصائص المنتخبات للتوقع لاحقاً
    team_features = ranking[ranking["Team"].isin(qualified_set)].copy()
    team_features = team_features.rename(columns={"Team": "team", "Rank": "rank", "Points": "points"})
    team_features = team_features.sort_values("rank")

    missing_teams = sorted(qualified_set - set(team_features["team"]))
    if missing_teams:
        print("WARNING: These qualified teams were not found in fifa_ranking.csv:")
        for t in missing_teams:
            print("-", t)

    # ترتيب الأعمدة النهائية
    final_cols = [
        "date", "year", "month", "home_team", "away_team", "home_score", "away_score", "goal_diff",
        "result", "tournament", "neutral", "home_rank", "away_rank", "home_points", "away_points",
        "rank_diff", "points_diff"
    ]
    matches = matches[final_cols].sort_values("date")

    matches.to_csv(OUT_MATCHES, index=False, encoding="utf-8-sig")
    team_features.to_csv(OUT_TEAMS, index=False, encoding="utf-8-sig")

    print(f"Saved: {OUT_MATCHES}")
    print(f"Saved: {OUT_TEAMS}")
    print(f"Cleaned matches: {len(matches)}")
    print(f"Teams with ranking: {len(team_features)} / {len(QUALIFIED_TEAMS)}")


if __name__ == "__main__":
    main()
