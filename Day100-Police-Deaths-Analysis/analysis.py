from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

STATE_ABBR_TO_NAME = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah",
    "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming", "DC": "District of Columbia",
}

RACE_LABELS = {
    "W": "White (non-Hispanic)",
    "B": "Black (non-Hispanic)",
    "H": "Hispanic",
    "A": "Asian",
    "N": "Native American",
    "O": "Other",
}


def load_shootings(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    rename_map = {
        "Date": "date",
        "State": "state",
        "Race": "race",
        "Age": "age",
        "Gender": "gender",
        "Armed": "armed",
        "Signs of mental illness": "signs_of_mental_illness",
        "Body camera": "body_camera",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["year"] = df["date"].dt.year
    df["state"] = df["state"].astype(str).str.strip().str.upper()
    df["state_name"] = df["state"].map(STATE_ABBR_TO_NAME)
    df["race_clean"] = df["race"].astype(str).str.strip().str.upper().map(RACE_LABELS).fillna("Unknown")
    return df.dropna(subset=["date", "state_name"]).copy()


def load_census(csv_path: Path) -> pd.DataFrame:
    """
    Expected columns in census_state_metrics.csv:
      state_name, population, poverty_rate_pct, hs_grad_rate_pct,
      median_household_income, pct_white, pct_black, pct_hispanic, pct_asian
    """
    census = pd.read_csv(csv_path)
    census["state_name"] = census["state_name"].astype(str).str.strip()
    return census


def build_state_summary(shootings: pd.DataFrame, census: pd.DataFrame) -> pd.DataFrame:
    n_years = max(1, shootings["year"].nunique())
    counts = (
        shootings.groupby("state_name")
        .agg(
            total_shootings=("date", "count"),
            mental_illness_cases=("signs_of_mental_illness", lambda s: (s == True).sum()),
            body_cam_cases=("body_camera", lambda s: (s == True).sum()),
        )
        .reset_index()
    )

    merged = census.merge(counts, on="state_name", how="left")
    merged["total_shootings"] = merged["total_shootings"].fillna(0)
    merged["annual_avg_shootings"] = merged["total_shootings"] / n_years
    merged["annual_rate_per_100k"] = (merged["annual_avg_shootings"] / merged["population"]) * 100_000
    merged["mental_illness_share_pct"] = np.where(
        merged["total_shootings"] > 0,
        merged["mental_illness_cases"] / merged["total_shootings"] * 100,
        np.nan,
    )
    return merged


def correlation_table(state_df: pd.DataFrame) -> pd.DataFrame:
    features = [
        "poverty_rate_pct",
        "hs_grad_rate_pct",
        "median_household_income",
        "pct_black",
        "pct_hispanic",
        "pct_white",
    ]
    rows = []
    target = state_df["annual_rate_per_100k"]
    for col in features:
        if col not in state_df.columns:
            continue
        sub = state_df[[col, "annual_rate_per_100k"]].dropna()
        r, p_val = stats.pearsonr(sub[col], sub["annual_rate_per_100k"])
        rho, sp_val = stats.spearmanr(sub[col], sub["annual_rate_per_100k"])
        rows.append({
            "metric": col,
            "pearson_r": round(r, 3),
            "pearson_p": round(p_val, 4),
            "spearman_rho": round(rho, 3),
            "spearman_p": round(sp_val, 4),
        })
    return pd.DataFrame(rows)