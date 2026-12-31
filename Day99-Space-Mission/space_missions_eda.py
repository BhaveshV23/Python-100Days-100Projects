import re
from pathlib import Path
import numpy as np
import pandas as pd


def load_and_clean(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)

    # Drop accidental index columns if present
    df = df.loc[:, ~df.columns.str.contains(r"^Unnamed")]

    # Parse timestamps (UTC-aware where available, fallback to naive parse)
    dt = pd.to_datetime(df["Date"], errors="coerce", utc=True)
    df["dt"] = dt
    df["year"] = df["dt"].dt.year
    df["month"] = df["dt"].dt.month
    df["month_name"] = df["dt"].dt.strftime("%b")
    df["decade"] = (df["year"] // 10) * 10

    # Extract country from the last segment of Location (e.g., "Cape Canaveral, FL, USA" -> "USA")
    df["country"] = (
        df["Location"]
        .fillna("")
        .apply(lambda s: s.split(",")[-1].strip() if s else "Unknown")
    )
    # Normalize historical naming quirks if needed
    country_map = {
        "Russia": "Russian Federation",
        "Gran Canaria": "Spain",
        "Yellow Sea": "China",
        "Pacific Missile Range Facility": "USA",
        "Shahrud Missile Test Site": "Iran",
        "Barents Sea": "Russian Federation",
    }
    df["country_clean"] = df["country"].replace(country_map)

    # Clean Mission Cost (often strings with commas, whitespace, or NaN)
    cost_col = " Rocket" if " Rocket" in df.columns else None
    raw_price = df["Price"] if "Price" in df.columns else pd.Series(np.nan, index=df.index)
    df["cost_m_usd"] = pd.to_numeric(
        raw_price.astype(str).str.replace(r"[^0-9.]", "", regex=True),
        errors="coerce",
    )

    # Normalize Mission Status into clean buckets
    status_col = "Mission_Status" if "Mission_Status" in df.columns else "Mission Status"
    status_raw = df[status_col].fillna("Unknown").str.strip()
    df["status_group"] = np.where(
        status_raw == "Success",
        "Success",
        np.where(status_raw == "Failure", "Failure", "Partial / Prelaunch Failure"),
    )
    df["is_success"] = (status_raw == "Success").astype(int)
    df["is_failure"] = status_raw.isin(["Failure", "Partial Failure", "Prelaunch Failure"]).astype(int)

    # Clean Organisation names
    org_col = "Organisation" if "Organisation" in df.columns else "Company Name"
    df["org"] = df[org_col].fillna("Unknown").str.strip()

    # Optional: rocket status if present
    rocket_status_col = "Rocket_Status" if "Rocket_Status" in df.columns else "Status Rocket"
    if rocket_status_col in df.columns:
        df["rocket_active"] = df[rocket_status_col].astype(str).str.contains("Active", case=False, na=False)

    return df.dropna(subset=["year"]).copy()