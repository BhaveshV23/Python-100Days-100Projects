from flask import Flask, render_template, request
import requests

app = Flask(__name__)

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    80: "Rain showers",
    95: "Thunderstorm",
}


def geocode_city(city: str) -> dict | None:
    resp = requests.get(
        GEOCODE_URL,
        params={"name": city, "count": 1, "language": "en", "format": "json"},
        timeout=10,
    )
    resp.raise_for_status()
    results = resp.json().get("results") or []
    return results[0] if results else None


def fetch_forecast(lat: float, lon: float) -> dict:
    resp = requests.get(
        FORECAST_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "auto",
        },
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


@app.route("/", methods=["GET"])
def index():
    city = (request.args.get("city") or "Pune").strip()
    weather = None
    error = None

    try:
        place = geocode_city(city)
        if not place:
            error = f"Could not find a location matching '{city}'."
        else:
            data = fetch_forecast(place["latitude"], place["longitude"])
            current = data["current"]
            daily = data["daily"]

            days = []
            for i, date_str in enumerate(daily["time"]):
                code = daily["weather_code"][i]
                days.append(
                    {
                        "date": date_str,
                        "condition": WEATHER_CODES.get(code, f"Code {code}"),
                        "max_c": daily["temperature_2m_max"][i],
                        "min_c": daily["temperature_2m_min"][i],
                        "precip_prob": daily["precipitation_probability_max"][i],
                    }
                )

            cur_code = current["weather_code"]
            weather = {
                "name": place["name"],
                "region": place.get("admin1", ""),
                "country": place.get("country", ""),
                "timezone": data.get("timezone", ""),
                "temp_c": current["temperature_2m"],
                "feels_like_c": current["apparent_temperature"],
                "humidity": current["relative_humidity_2m"],
                "wind_kmh": current["wind_speed_10m"],
                "condition": WEATHER_CODES.get(cur_code, f"Code {cur_code}"),
                "days": days,
            }
    except requests.RequestException as exc:
        error = f"API request failed: {exc}"

    return render_template("index.html", city=city, weather=weather, error=error)


if __name__ == "__main__":
    app.run(debug=True)