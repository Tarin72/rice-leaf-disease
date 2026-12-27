"""Weather helper: reads the free Open-Meteo forecast (no account or key). Needs internet.
No Streamlit code here."""
import json
import urllib.parse
import urllib.request

# approximate coordinates of the division headquarters
PLACES = {
    "Dhaka": (23.8103, 90.4125), "Chattogram": (22.3569, 91.7832), "Rajshahi": (24.3745, 88.6042),
    "Khulna": (22.8456, 89.5403), "Barishal": (22.7010, 90.3535), "Sylhet": (24.8949, 91.8687),
    "Rangpur": (25.7439, 89.2752), "Mymensingh": (24.7471, 90.4203),
}


def fetch(place, timeout=8):
    """Returns {"now": {...}, "days": [{...}, ...]}. Raises an error if there is no internet or the reply is odd."""
    lat, lon = PLACES[place]
    params = {
        "latitude": lat, "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
        "timezone": "Asia/Dhaka", "forecast_days": 3,
    }
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=timeout) as reply:
        data = json.loads(reply.read().decode("utf-8"))
    cur, daily = data["current"], data["daily"]
    now = {"temp": cur["temperature_2m"], "humidity": cur["relative_humidity_2m"],
           "rain": cur["precipitation"], "wind": cur["wind_speed_10m"]}
    days = [{"date": d, "max": mx, "min": mn, "rain": rs, "chance": pp}
            for d, mx, mn, rs, pp in zip(daily["time"], daily["temperature_2m_max"], daily["temperature_2m_min"],
                                         daily["precipitation_sum"], daily["precipitation_probability_max"])]
    return {"now": now, "days": days}
