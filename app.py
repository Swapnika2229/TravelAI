from flask import Flask, render_template, request, jsonify, send_file
from dotenv import load_dotenv
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import requests
import json
import os
import io
import urllib.parse
import urllib.request

load_dotenv()

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

def load_destinations():
    path = os.path.join(DATA_DIR, "destinations.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print("Destination database error:", e)
        return []

DESTINATIONS = load_destinations()

def calculate_days(start_date, end_date):
    """Calculate inclusive calendar days for a trip."""
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()

        days = (end - start).days + 1

        return max(days, 1)

    except (ValueError, TypeError):
        return 1

def score_destination(destination, companion, experiences, budget, days):
    score = 0
    reasons = []

    companion = companion.lower().strip()
    best_for = [x.lower() for x in destination.get("best_for", [])]
    styles = [x.lower() for x in destination.get("styles", [])]

    if companion in best_for:
        score += 30
        reasons.append(f"Well suited for {companion} travel")

    matches = []
    for exp in experiences:
        if exp.lower() in styles:
            matches.append(exp)

    if matches:
        score += min(len(matches) * 10, 30)
        reasons.append("Matches: " + ", ".join(matches[:3]))

    if budget <= 15000:
        level = "low"
    elif budget <= 50000:
        level = "medium"
    else:
        level = "high"

    dest_budget = destination.get("budget", "medium").lower()
    if dest_budget == level:
        score += 20
        reasons.append("Fits your budget range")
    elif dest_budget == "low" and level == "medium":
        score += 15
        reasons.append("Offers budget-friendly options")
    elif dest_budget == "medium" and level == "high":
        score += 15
        reasons.append("Comfortable within your budget")

    try:
        lo, hi = [int(x) for x in destination.get("ideal_days", "2-5").split("-")]
        if lo <= days <= hi:
            score += 10
            reasons.append(f"Good fit for a {days}-day trip")
        else:
            score += 5
    except Exception:
        pass

    return min(score, 100), reasons

def make_budget(total, days, travelers):
    total = max(float(total), 0)
    travelers = max(int(travelers), 1)
    days = max(int(days), 1)

    transport = round(total * 0.30)
    hotel = round(total * 0.28)
    food = round(total * 0.18)
    activities = round(total * 0.16)
    buffer = max(round(total - transport - hotel - food - activities), 0)

    return [
        {"label": "Transport", "value": transport, "percent": 30},
        {"label": "Stay", "value": hotel, "percent": 28},
        {"label": "Food", "value": food, "percent": 18},
        {"label": "Activities", "value": activities, "percent": 16},
        {"label": "Flex / Buffer", "value": buffer, "percent": 8},
    ]



def make_itinerary(destination, days, interests, food_pref, pace="Balanced"):
    print("DESTINATION HIGHLIGHTS:", destination.get("highlights", []))

    highlights = destination.get("highlights", [])
    print("GOA HIGHLIGHTS LOADED:", highlights)

    if not highlights:
        highlights = [
            "Local highlights",
            "Popular attractions",
            "Local markets"
        ]

    # Clean the attraction list and remove duplicates
    unique_highlights = []
    seen = set()

    for place in highlights:
        place = str(place).strip()

        if place and place.lower() not in seen:
            unique_highlights.append(place)
            seen.add(place.lower())

    # Select the number of main attractions based on travel pace
    attraction_limits = {
        "Relaxed": 1,
        "Balanced": 2,
        "Adventure-packed": 3
    }

    pace = pace if pace in attraction_limits else "Balanced"
    attraction_limit = attraction_limits[pace]

    itinerary = []
    used_places = set()
    days = max(1, int(days))

    destination_name = destination.get("name", "your destination")

    interest_text = str(interests).strip() if interests else ""
    food_text = str(food_pref).strip() if food_pref else "local"

    for day in range(1, days + 1):
        remaining = [
            place for place in unique_highlights
            if place.lower() not in used_places
        ]

        if day == 1:
            title = "Arrival & first impressions"

            items = [
                "Travel from your origin to the destination",
                "Check in and explore the local area"
            ]

            if remaining:
                place = remaining.pop(0)
                items.append(f"Visit {place}")
                used_places.add(place.lower())
            else:
                items.append("Enjoy a relaxed introduction to the destination")

        elif day == days:
            title = "Final exploration & departure"

            items = []

            if remaining:
                place = remaining.pop(0)
                items.append(f"Explore {place}")
                used_places.add(place.lower())

            items.extend([
                "Enjoy a final local experience",
                "Check out and begin your return journey"
            ])

        else:
            title = f"Discover {destination_name} – Day {day}"

            items = []

            # Add attractions according to the selected travel pace
            for place in remaining[:attraction_limit]:
                items.append(f"Visit {place}")
                used_places.add(place.lower())

            if pace == "Relaxed":
                items.append(
                    "Keep the rest of the day free for relaxation, "
                    "cafés or a leisurely local experience"
                )

            else:
                # Preserve personalized activities for other travel paces
                if interest_text:
                    items.append(
                        f"Enjoy experiences related to your interests: {interest_text}"
                    )
                elif food_text.lower() not in ("any", "none", ""):
                    items.append(
                        f"Enjoy local food options suited to your preference: {food_text}"
                    )
                else:
                    items.append("Enjoy local cuisine and free time")

                if len(items) < 3:
                    items.append("Explore the surrounding area at your own pace")

        itinerary.append({
            "day": day,
            "title": title,
            "items": items
        })

    return itinerary



@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/health")
def health():
    return jsonify({
        "status": "online",
        "destination_database": len(DESTINATIONS),
        "ai_provider": "Local Travel Intelligence Engine",
        "groq_required": False
    })


@app.route("/api/train-details", methods=["POST"])
def train_details():
    api_key = os.getenv("QRAIL_API_KEY")

    if not api_key:
        return jsonify({
            "success": False,
            "error": "Qrail API key is not configured."
        }), 503

    data = request.get_json(silent=True) or {}
    train_number = str(data.get("train", "")).strip()

    if not train_number.isdigit() or not (1 <= len(train_number) <= 6):
        return jsonify({
            "success": False,
            "error": "Enter a valid train number."
        }), 400

    try:
        response = requests.post(
            "https://api.qrail.in/api/v1/trains/details",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={"train": int(train_number)},
            timeout=15
        )

        if not response.ok:
            app.logger.warning(
                "Qrail request failed with HTTP %s. Response: %s",
                response.status_code,
                response.text[:500]
            )
            return jsonify({
                "success": False,
                "error": "Qrail could not retrieve train details. Please try again later."
            }), 502

        try:
            result = response.json()
        except ValueError:
            return jsonify({
                "success": False,
                "error": "Qrail returned an unreadable response."
            }), 502

        return jsonify({
            "success": True,
            "source": "Qrail",
            "train": result
        })

    except requests.RequestException:
        return jsonify({
            "success": False,
            "error": "Unable to connect to Qrail right now."
        }), 502


@app.route("/api/recommend-destinations", methods=["POST"])
def recommend_destinations():
    try:
        data = request.get_json(force=True) or {}
        companion = data.get("companion", "")
        experiences = data.get("experiences", [])
        budget = float(data.get("budget", 0))
        days = calculate_days(data.get("start_date", ""), data.get("end_date", ""))

        recommendations = []
        for destination in DESTINATIONS:
            score, reasons = score_destination(
                destination, companion, experiences, budget, days
            )
            recommendations.append({
                "name": destination.get("name", "Unknown"),
                "state": destination.get("state", ""),
                "score": score,
                "reasons": reasons,
                "highlights": destination.get("highlights", []),
                "foods": destination.get("foods", []),
                "type": destination.get("type", []),
                "budget": destination.get("budget", "medium"),
                "ideal_days": destination.get("ideal_days", "")
            })

        recommendations.sort(key=lambda x: x["score"], reverse=True)

        return jsonify({
            "success": True,
            "days": days,
            "recommendations": recommendations[:6]
        })
    except Exception as e:
        print("Recommendation error:", e)
        return jsonify({"success": False, "error": str(e)}), 500

def get_clothing_guide(destination):
    clothing_guides = {
        "Goa": [
            "Light cotton clothes for daytime",
            "Comfortable sandals or breathable shoes",
            "Light evening layer for coastal breezes",
            "Sunglasses, hat and sunscreen",
            "Compact umbrella or light rain jacket",
            "Modest clothing for churches and temples"
        ],

        "Manali": [
            "Warm layers and thermal innerwear",
            "Jacket or fleece for cold evenings",
            "Comfortable trekking shoes",
            "Warm socks and gloves",
            "Beanie or cap",
            "Rain protection during wet weather"
        ],

        "Jaipur": [
            "Light breathable cotton clothes",
            "Comfortable walking shoes",
            "Light scarf or stole for sun protection",
            "Sunglasses and hat",
            "Light evening layer during cooler months",
            "Modest clothing for forts and religious places"
        ],

        "Rishikesh": [
            "Comfortable lightweight clothes",
            "Trekking or sports shoes",
            "Quick-dry clothes for outdoor activities",
            "Light jacket for cooler evenings",
            "Sunglasses and sunscreen",
            "Modest clothing for temples and ashrams"
        ],

        "Munnar": [
            "Light comfortable clothes",
            "Light jacket or sweater",
            "Comfortable walking or trekking shoes",
            "Rain jacket or compact umbrella",
            "Socks suitable for outdoor walks",
            "Sunglasses and sunscreen"
        ],

        "Udaipur": [
            "Light breathable clothes",
            "Comfortable walking shoes",
            "Light evening layer",
            "Sunglasses and hat",
            "Comfortable clothes for sightseeing",
            "Modest clothing for temples and heritage sites"
        ],

        "Ladakh": [
            "Thermal inner layers",
            "Insulated jacket",
            "Warm gloves and woollen socks",
            "Sturdy trekking shoes",
            "Warm cap or beanie",
            "UV-protection sunglasses"
        ],

        "Kashmir": [
            "Warm layered clothing",
            "Jacket or insulated outer layer",
            "Warm socks and gloves",
            "Comfortable walking shoes",
            "Warm cap or beanie",
            "Rain or snow protection when required"
        ]
    }

    default_clothing = [
        "Comfortable weather-appropriate clothing",
        "Comfortable walking shoes",
        "Light outer layer for changing temperatures",
        "Sunglasses and sun protection",
        "Compact rain protection",
        "Modest clothing for religious and cultural places"
    ]

    return clothing_guides.get(destination, default_clothing)

@app.route("/api/weather", methods=["GET"])
def get_weather():
    destination = request.args.get("destination", "").strip()

    if not destination:
        return jsonify({
            "success": False,
            "error": "Destination is required"
        }), 400

    try:
        # ---------------------------------------------------------
        # 1. Convert destination name into latitude/longitude
        # ---------------------------------------------------------
        
        if destination.lower() == "goa":
            location = {
                "name": "Panaji",
                "admin1": "Goa",
                "latitude": 15.4909,
                "longitude": 73.8278
            }

        elif destination.lower() == "manali":
            location = {
                "name": "Manali",
                "admin1": "Himachal Pradesh",
                "latitude": 32.243177,
                "longitude": 77.189246
            }

        else:
            geo_params = urllib.parse.urlencode({
                "name": destination,
                "count": 10,
                "language": "en",
                "format": "json",
                "countryCode": "IN"
            })

            geo_url = (
                "https://geocoding-api.open-meteo.com/v1/search?"
                + geo_params
            )

            with urllib.request.urlopen(geo_url, timeout=8) as response:
                geo_data = json.loads(response.read().decode("utf-8"))

            results = geo_data.get("results", [])

            if not results:
                return jsonify({
                    "success": False,
                    "error": f"Could not find weather location for {destination}"
                }), 404

            location = results[0]

            geo_params = urllib.parse.urlencode({
                "name": destination,
                "count": 1,
                "language": "en",
                "format": "json",
                "countryCode": "IN"
            })

            geo_url = (
                "https://geocoding-api.open-meteo.com/v1/search?"
                + geo_params
            )

            with urllib.request.urlopen(geo_url, timeout=8) as response:
                geo_data = json.loads(response.read().decode("utf-8"))

            results = geo_data.get("results", [])

            if not results:
                return jsonify({
                    "success": False,
                    "error": f"Could not find weather location for {destination}"
                }), 404

            location = results[0]

        latitude = location.get("latitude")
        longitude = location.get("longitude")

        # ---------------------------------------------------------
        # 2. Get current weather
        # ---------------------------------------------------------
        weather_params = urllib.parse.urlencode({
            "latitude": latitude,
            "longitude": longitude,
            "current": (
                "temperature_2m,"
                "relative_humidity_2m,"
                "apparent_temperature,"
                "precipitation,"
                "rain,"
                "weather_code"
            ),
            "daily": (
                "weather_code,"
                "temperature_2m_max,"
                "temperature_2m_min,"
                "precipitation_probability_max"
            ),
            "forecast_days": 7,
            "timezone": "auto",
            "temperature_unit": "celsius"
        })

        weather_url = (
            "https://api.open-meteo.com/v1/forecast?"
            + weather_params
        )

        with urllib.request.urlopen(weather_url, timeout=8) as response:
            weather_data = json.loads(
                response.read().decode("utf-8")
            )

        current = weather_data.get("current", {})

        # ---------------------------------------------------------
        # 3. Convert WMO weather code into a readable condition
        # ---------------------------------------------------------
        weather_codes = {
            0: "Clear sky",
            1: "Mainly clear",
            2: "Partly cloudy",
            3: "Overcast",

            45: "Fog",
            48: "Depositing rime fog",

            51: "Light drizzle",
            53: "Moderate drizzle",
            55: "Dense drizzle",

            56: "Light freezing drizzle",
            57: "Dense freezing drizzle",

            61: "Slight rain",
            63: "Moderate rain",
            65: "Heavy rain",

            66: "Light freezing rain",
            67: "Heavy freezing rain",

            71: "Slight snowfall",
            73: "Moderate snowfall",
            75: "Heavy snowfall",

            77: "Snow grains",

            80: "Slight rain showers",
            81: "Moderate rain showers",
            82: "Violent rain showers",

            85: "Slight snow showers",
            86: "Heavy snow showers",

            95: "Thunderstorm",
            96: "Thunderstorm with slight hail",
            99: "Thunderstorm with heavy hail"
        }

        daily = weather_data.get("daily", {})
        
        forecast = []
        
        for i, date in enumerate(daily.get("time", [])):
            code = daily["weather_code"][i]
        
            forecast.append({
                "date": date,
                "condition": weather_codes.get(
                        code, "Conditions unavailable"
                ),
                "max_temp": daily["temperature_2m_max"][i],
                "min_temp": daily["temperature_2m_min"][i],
                "rain_chance": daily["precipitation_probability_max"][i]
            })

        weather_code = current.get("weather_code")
        condition = weather_codes.get(
            weather_code,
            "Current conditions available"
        )

        # ---------------------------------------------------------
        # 4. Prepare dashboard-friendly values
        # ---------------------------------------------------------
        temperature = current.get("temperature_2m")
        feels_like = current.get("apparent_temperature")
        humidity = current.get("relative_humidity_2m")
        precipitation = current.get("precipitation")
        rain = current.get("rain")

        # Travel safety alerts
        alerts = []

        if weather_code in [65, 67, 82, 95, 96, 99]:
            alerts.append(
                "Severe weather alert: Heavy rain or thunderstorms may affect travel."
            )

        if temperature is not None and temperature >= 40:
            alerts.append(
                "Extreme heat alert: Stay hydrated and avoid prolonged outdoor activities."
            )

        if humidity is not None and humidity >= 90:
            alerts.append(
                "High humidity advisory: Stay hydrated and take breaks during outdoor activities."
            )

        if not alerts:
            alerts.append(
                "No major weather alerts based on current conditions."
            )

        weather = {
            "temperature": (
                f"{round(temperature)}°C"
                if temperature is not None
                else "—"
            ),

            "condition": condition,
            "alerts": alerts,

            "rain": (
                f"{rain:.1f} mm"
                if isinstance(rain, (int, float))
                else "—"
            ),

            "humidity": (
                f"{round(humidity)}%"
                if humidity is not None
                else "—"
            ),

            "feels_like": (
                f"{round(feels_like)}°C"
                if feels_like is not None
                else "—"
            ),

            "precipitation": (
                f"{precipitation:.1f} mm"
                if isinstance(precipitation, (int, float))
                else "—"
            )
        }

        return jsonify({
            "success": True,
            "destination": destination,
            "location": {
                "name": location.get("name", destination),
                "state": location.get("admin1", ""),
                "latitude": latitude,
                "longitude": longitude
            },
            "weather": weather,
            "forecast": forecast,
            "source": "Open-Meteo"
        })

    except Exception as e:
        print("Live weather error:", e)

        return jsonify({
            "success": False,
            "error": "Live weather service is temporarily unavailable."
        }), 503

@app.route("/api/generate-plan", methods=["POST"])
def generate_plan():
    try:
        data = request.get_json(force=True) or {}
        destination_name = data.get("destination", "")
        destination = next(
            (d for d in DESTINATIONS if d.get("name", "").lower() == destination_name.lower()),
            None
        )

        if not destination:
            return jsonify({"success": False, "error": "Destination not found"}), 404

        days = calculate_days(data.get("start_date", ""), data.get("end_date", ""))
        travelers = max(int(data.get("travelers", 1)), 1)
        budget = float(data.get("budget", 0))
        interests = data.get("interests", "")
        food = data.get("food", "Any")
        companion = data.get("companion", "Solo")
        pace = data.get("pace", "Balanced")

        if pace not in ("Relaxed", "Balanced", "Adventure-packed"):
            pace = "Balanced"

        budget_breakdown = make_budget(budget, days, travelers)
        itinerary = make_itinerary(destination, days, interests, food, pace)

        daily_budget = round(budget / days) if days else round(budget)
        per_person = round(budget / travelers) if travelers else round(budget)

        hotel_map = {
            "Budget": "Smart budget stays and hostels",
            "Standard": "Comfortable 3-star stays",
            "Premium": "Premium 4-star stays",
            "Luxury": "Luxury hotels and resorts"
        }

        transport_map = {
            "Flight": "Flight-focused route",
            "Train": "Train-focused route",
            "Bus": "Bus-focused route",
            "Any": "Best-value transport option"
        }

        plan = {
            "destination": destination["name"],
            "state": destination["state"],
            "days": days,
            "travelers": travelers,
            "budget": budget,
            "per_person": per_person,
            "daily_budget": daily_budget,
            "companion": companion,
            "experiences": data.get("experiences", []),
            "origin": data.get("origin", ""),
            "transport": data.get("transport", "Any"),
            "transport_label": transport_map.get(data.get("transport", "Any"), "Best-value transport option"),
            "hotel": data.get("hotel", "Standard"),
            "hotel_label": hotel_map.get(data.get("hotel", "Standard"), "Comfortable stays"),
            "food": food,
            "interests": interests,
            "pace": pace,
            "highlights": destination.get("highlights", []),
            "foods": destination.get("foods", []),
            "types": destination.get("type", []),
            "budget_breakdown": budget_breakdown,
            "itinerary": itinerary,
            "packing": [
                "Government ID and digital copies",
                "Travel essentials",
                "Comfortable walking shoes",
                "Phone charger / power bank",
                "Basic medicines and personal essentials",
                "Reusable water bottle"
            ],

            "clothing": get_clothing_guide(destination["name"]),

            "tips": [
                "Keep emergency contacts and bookings accessible offline.",
                "Leave some budget as a flexible buffer.",
                "Check official transport and attraction timings before departure.",
                "Respect local rules, culture and environmental guidelines."
            ]
        }

        return jsonify({"success": True, "plan": plan})
    except Exception as e:
        print("Plan generation error:", e)
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/download-plan", methods=["POST"])
def download_plan():
    try:
        plan = request.get_json(force=True) or {}
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            rightMargin=16*mm, leftMargin=16*mm,
            topMargin=16*mm, bottomMargin=16*mm
        )
        styles = getSampleStyleSheet()

        pdfmetrics.registerFont(
            TTFont("Arial", r"C:\Windows\Fonts\arial.ttf")
        )

        for style_name in ["Normal", "Title", "Heading2", "Heading3"]:
            styles[style_name].fontName = "Arial"
        story = []

        story.append(Paragraph("TravelAI — Personalized Travel Plan", styles["Title"]))
        story.append(Spacer(1, 8))
        story.append(Paragraph(
            f"<b>{plan.get('destination','Trip')}</b> • {plan.get('days',1)} days • "
            f"{plan.get('travelers',1)} traveler(s) • Budget ₹{plan.get('budget',0):,.0f}",
            styles["Normal"]
        ))
        story.append(Spacer(1, 12))

        story.append(Paragraph("Trip Profile", styles["Heading2"]))
        profile = [
            ["Origin", plan.get("origin","—")],
            ["Companion", plan.get("companion","—")],
            ["Transport", plan.get("transport","—")],
            ["Stay", plan.get("hotel","—")],
            ["Food", plan.get("food","—")],
            ["Travel Pace", plan.get("pace", "Balanced")],
            ["Interests", plan.get("interests","—") or "General exploration"],
        ]
        table = Table(profile, colWidths=[42*mm, 130*mm])
        table.setStyle(TableStyle([
            ("GRID", (0,0), (-1,-1), 0.4, colors.grey),
            ("BACKGROUND", (0,0), (0,-1), colors.whitesmoke),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("PADDING", (0,0), (-1,-1), 6),
            ("FONTNAME", (0,0), (-1,-1), "Arial"),
        ]))
        story.append(table)
        story.append(Spacer(1, 12))

        story.append(Paragraph("Budget Breakdown", styles["Heading2"]))
        budget_rows = [["Category", "Amount"]]
        for item in plan.get("budget_breakdown", []):
            budget_rows.append([item["label"], f"₹{item['value']:,.0f}"])
        bt = Table(budget_rows, colWidths=[100*mm, 72*mm])
        bt.setStyle(TableStyle([
            ("GRID", (0,0), (-1,-1), 0.4, colors.grey),
            ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
            ("PADDING", (0,0), (-1,-1), 6),
            ("FONTNAME", (0,0), (-1,-1), "Arial"),
        ]))
        story.append(bt)
        story.append(Spacer(1, 12))

        story.append(Paragraph("Day-by-Day Itinerary", styles["Heading2"]))
        for day in plan.get("itinerary", []):
            story.append(Paragraph(
                f"<b>Day {day['day']}: {day['title']}</b>",
                styles["Heading3"]
            ))
            for item in day["items"]:
                story.append(Paragraph("• " + item, styles["Normal"]))
            story.append(Spacer(1, 5))

        story.append(Paragraph("Packing Checklist", styles["Heading2"]))
        for item in plan.get("packing", []):
            story.append(Paragraph("☐ " + item, styles["Normal"]))

        doc.build(story)
        buffer.seek(0)

        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"TravelAI_{plan.get('destination','Trip')}_Plan.pdf",
            mimetype="application/pdf"
        )
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/crowd-forecast", methods=["GET"])
def crowd_forecast():
    from datetime import datetime

    destination_name = request.args.get("destination", "").strip()
    requested_date = request.args.get("date", "").strip()

    if not destination_name:
        return jsonify({
            "success": False,
            "error": "Destination is required."
        }), 400

    destination = next(
        (
            d for d in DESTINATIONS
            if d.get("name", "").lower() == destination_name.lower()
        ),
        None
    )

    if not destination:
        return jsonify({
            "success": False,
            "error": "Destination not found."
        }), 404

    try:
        forecast_date = (
            datetime.strptime(requested_date, "%Y-%m-%d").date()
            if requested_date
            else datetime.now().date()
        )

        # Typical estimated sightseeing crowd pattern.
        hourly_pattern = {
            8: 20, 9: 30, 10: 48, 11: 62,
            12: 68, 13: 55, 14: 48, 15: 58,
            16: 72, 17: 78, 18: 65, 19: 48,
            20: 35, 21: 25, 22: 15
        }

        # Small deterministic variation between destinations.
        name = destination.get("name", "")
        destination_offset = (sum(ord(c) for c in name) % 7) - 3

        # Weekends generally have higher sightseeing demand.
        weekend_offset = 12 if forecast_date.weekday() >= 5 else 0

        hourly_forecast = []

        for hour, base_crowd in hourly_pattern.items():
            crowd_index = max(
                0,
                min(100, base_crowd + destination_offset + weekend_offset)
            )

            if crowd_index < 30:
                level = "Quiet"
            elif crowd_index < 55:
                level = "Moderate"
            elif crowd_index < 75:
                level = "Busy"
            else:
                level = "Very Busy"

            hourly_forecast.append({
                "hour": hour,
                "time": datetime.strptime(
                    str(hour), "%H"
                ).strftime("%I:%M %p"),
                "crowd_index": crowd_index,
                "level": level
            })

        # Find the least crowded consecutive 3-hour window.
        best_window = min(
            [
                hourly_forecast[i:i + 3]
                for i in range(len(hourly_forecast) - 2)
            ],
            key=lambda window: sum(
                item["crowd_index"] for item in window
            ) / 3
        )

        return jsonify({
            "success": True,
            "destination": destination.get("name"),
            "state": destination.get("state", ""),
            "date": forecast_date.isoformat(),
            "forecast": hourly_forecast,
            "best_visiting_time": {
                "from": best_window[0]["time"],
                "to": best_window[-1]["time"],
                "average_crowd": round(
                    sum(item["crowd_index"] for item in best_window) / 3
                )
            },
            "source": "TravelAI estimated crowd model",
            "disclaimer": (
                "Crowd levels are heuristic estimates, not live crowd "
                "measurements or verified visitor counts."
            )
        })

    except ValueError:
        return jsonify({
            "success": False,
            "error": "Invalid date. Use YYYY-MM-DD."
        }), 400

    except Exception as e:
        app.logger.exception("Crowd forecast error: %s", e)
        return jsonify({
            "success": False,
            "error": "Unable to generate crowd forecast."
        }), 500

@app.route("/api/destination-safety", methods=["GET"])
def destination_safety():
    destination_name = request.args.get("destination", "").strip()

    if not destination_name:
        return jsonify({
            "success": False,
            "error": "Destination is required."
        }), 400

    destination = next(
        (
            d for d in DESTINATIONS
            if d.get("name", "").lower() == destination_name.lower()
        ),
        None
    )

    if not destination:
        return jsonify({
            "success": False,
            "error": "Destination not found."
        }), 404

    # Destination-specific travel precautions.
    safety_profiles = {
        "manali": {
            "score": 76,
            "risk_level": "Moderate",
            "risk_factors": [
                "Mountain roads and sharp turns",
                "Sudden weather changes",
                "Slippery paths during rain or snowfall"
            ],
            "precautions": [
                "Check road and weather conditions before travelling.",
                "Carry warm clothing, even during daytime sightseeing.",
                "Use experienced local drivers for mountain routes.",
                "Avoid trekking on unfamiliar routes without proper guidance.",
                "Keep some essential medicines and water with you."
            ]
        },

        "goa": {
            "score": 82,
            "risk_level": "Moderate",
            "risk_factors": [
                "Sea currents and beach conditions",
                "Road traffic and two-wheeler travel",
                "Unfamiliar areas during late hours"
            ],
            "precautions": [
                "Swim only in areas permitted by lifeguards.",
                "Follow beach warning flags and local instructions.",
                "Wear a helmet when travelling by two-wheeler.",
                "Use registered transport services.",
                "Keep valuables secure in crowded tourist areas."
            ]
        },

        "jaipur": {
            "score": 84,
            "risk_level": "General awareness",
            "risk_factors": [
                "High temperatures during hot months",
                "Crowded markets and tourist attractions",
                "Road traffic"
            ],
            "precautions": [
                "Carry drinking water and sun protection.",
                "Use trusted transport for local sightseeing.",
                "Agree on prices before using local services.",
                "Keep valuables secure in crowded markets.",
                "Follow local rules at forts and heritage sites."
            ]
        },

        "rishikesh": {
            "score": 78,
            "risk_level": "Moderate",
            "risk_factors": [
                "River currents and changing water levels",
                "Adventure activities",
                "Uneven trekking and walking routes"
            ],
            "precautions": [
                "Follow river safety instructions and warning signs.",
                "Choose authorised adventure activity operators.",
                "Use appropriate safety equipment.",
                "Avoid entering rivers during unsafe conditions.",
                "Inform someone before going on longer treks."
            ]
        },

        "ladakh": {
            "score": 70,
            "risk_level": "Heightened precautions",
            "risk_factors": [
                "High altitude and possible altitude sickness",
                "Remote roads and limited nearby services",
                "Rapid weather changes"
            ],
            "precautions": [
                "Allow time to acclimatise before strenuous activities.",
                "Seek medical advice before high-altitude travel.",
                "Carry essential medicines and adequate water.",
                "Check road conditions before long journeys.",
                "Avoid travelling alone through remote routes."
            ]
        },

        "kashmir": {
            "score": 74,
            "risk_level": "Heightened precautions",
            "risk_factors": [
                "Changing weather conditions",
                "Mountain roads in some areas",
                "Local travel restrictions or advisories"
            ],
            "precautions": [
                "Check current official travel advisories before departure.",
                "Follow local authority instructions.",
                "Check road and weather conditions before travelling.",
                "Use recognised local transport services.",
                "Keep identification and important documents accessible."
            ]
        },

        "munnar": {
            "score": 82,
            "risk_level": "Moderate",
            "risk_factors": [
                "Hilly and winding roads",
                "Rain and reduced visibility",
                "Slippery walking trails"
            ],
            "precautions": [
                "Check weather conditions before sightseeing.",
                "Wear suitable footwear for outdoor trails.",
                "Avoid unfamiliar routes during heavy rain.",
                "Use experienced drivers on hill roads.",
                "Carry rain protection and drinking water."
            ]
        },

        "udaipur": {
            "score": 85,
            "risk_level": "General awareness",
            "risk_factors": [
                "Heat during warmer months",
                "Crowded heritage attractions",
                "Road traffic"
            ],
            "precautions": [
                "Stay hydrated during outdoor sightseeing.",
                "Use sun protection during daytime.",
                "Keep valuables secure in crowded areas.",
                "Use trusted transport services.",
                "Follow safety instructions around lakes and waterfronts."
            ]
        }
    }

    # Use a general profile for destinations without a curated entry.
    profile = safety_profiles.get(
        destination_name.lower(),
        {
            "score": 80,
            "risk_level": "General awareness",
            "risk_factors": [
                "Unfamiliar surroundings",
                "Local traffic and transport conditions",
                "Weather conditions may change"
            ],
            "precautions": [
                "Check local weather and official travel advisories.",
                "Use recognised transport and accommodation services.",
                "Keep valuables and personal documents secure.",
                "Share your itinerary with someone you trust.",
                "Keep emergency contacts accessible."
            ]
        }
    )

    return jsonify({
        "success": True,
        "destination": destination.get("name"),
        "state": destination.get("state", ""),
        "safety_score": profile["score"],
        "risk_level": profile["risk_level"],
        "risk_factors": profile["risk_factors"],
        "precautions": profile["precautions"],
        "source": "TravelAI destination safety guidance",
        "disclaimer": (
            "This is a heuristic awareness estimate based on general "
            "destination characteristics. It is not an official safety "
            "rating, live crime assessment, or guarantee of personal safety. "
            "Check current local and government advisories before travelling."
        )
    })

if __name__ == "__main__":
    print("=" * 62)
    print("TRAVELAI")
    print("Intelligent Travel Planning Platform")
    print("=" * 62)
    print(f"Loaded destinations: {len(DESTINATIONS)}")
    print("AI provider: Local Travel Intelligence Engine")
    print("Groq required: No")
    print("=" * 62)
    app.run(debug=True, host="127.0.0.1", port=5000)

