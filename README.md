# ✈️ TravelAI — AI Multi-Agent Travel Planner

An intelligent and personalized travel planning web application that helps users plan trips with AI-generated itineraries, budget insights, transportation guidance, weather forecasts, destination recommendations, and travel assistance.

TravelAI combines AI-powered planning with interactive maps and travel utilities to provide a comprehensive trip-planning experience.

---

## 🌍 Project Overview

Planning a trip involves researching destinations, organizing daily activities, estimating expenses, checking weather conditions, selecting transportation, and preparing for safety-related situations.

**TravelAI simplifies this process** by bringing essential travel planning features together in one web application.

Users can customize their trips according to their destination, duration, budget, travel preferences, and preferred pace.

## ✨ Key Features

### 🤖 AI-Powered Travel Planning
- Personalized destination recommendations
- AI-generated day-by-day travel itineraries
- Trip planning based on budget, preferences, and duration
- Multiple travel pace options: Relaxed, Balanced, and Adventure-packed
- Travel personality insights

### 🗺️ Interactive Travel Map
- Interactive destination maps using Leaflet
- OpenStreetMap integration
- Visual exploration of travel destinations

### 💰 Budget & Expense Analytics
- Estimated trip budget breakdown
- Expense tracking and analytics
- Browser-local expense data storage
- Expense visualization and insights

### 🌦️ Weather Intelligence
- Current weather information
- 7-day weather forecast
- Weather-aware packing and clothing recommendations
- Open-Meteo integration

### 🚆 Transportation Planner
- Transportation planning assistance
- Train timetable information
- Railway quick-service links
- Train schedule CSV export
- Sample timetable fallback when external railway lookup is unavailable

### 🧳 Smart Packing Assistant
- Personalized packing checklist
- Clothing recommendations based on destination weather
- Travel tips and preparation guidance

### 🛡️ Travel Safety & Emergency Assistance
- Destination safety overview
- Crowd forecast insights
- Emergency contact information
- SOS location assistance using GPS
- Location sharing and copying support

### 💬 AI Travel Chatbot
- Interactive travel assistance
- Travel-related questions and recommendations
- Conversational trip guidance

### 📄 PDF Travel Report
- Generate a PDF travel report
- Includes itinerary and trip information
- Provides a convenient trip-planning document

---

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Backend Framework | Flask |
| AI Integration | Groq API, LangGraph |
| Frontend | HTML5, CSS3, JavaScript |
| Mapping | Leaflet, OpenStreetMap |
| Weather API | Open-Meteo |
| PDF Generation | ReportLab |
| Configuration | python-dotenv |
| Data Storage | JSON, Browser Local Storage |

---

## 📸 Screenshots

### 1. Homepage
![TravelAI Homepage](travelai_screenshots/01-homepage.png)

### 2. Trip Planner
![TravelAI Trip Planner](travelai_screenshots/02-trip-planner.png)

### 3. Interactive Map
![TravelAI Interactive Map](travelai_screenshots/03-interactive-map.png)

### 4. AI-Generated Itinerary & Weather
![TravelAI Itinerary and Weather](travelai_screenshots/04-itinerary-weather.png)

### 5. Expense Analytics
![TravelAI Expense Analytics](travelai_screenshots/05-expense-analytics.png)

### 6. Travel Dashboard
![TravelAI Travel Dashboard](travelai_screenshots/06-travel-dashboard.png)

### 7. Transport Planner
![TravelAI Transport Planner](travelai_screenshots/07-transport-planner.png)

### 8. Transport Details
![TravelAI Transport Details](travelai_screenshots/08-transport-details.png)

---

## ⚙️ Installation & Setup

### Prerequisites
- Python 3.10 or later
- Git
- Groq API key

### 1. Clone the Repository

```bash
git clone https://github.com/Swapnika2229/TravelAI.git
cd TravelAI
```

### 2. Create a Virtual Environment

```powershell
python -m venv venv
```

### 3. Activate the Virtual Environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file in the project root directory.

Add your Groq API key using the environment variable name expected by `app.py`.

Example:

```env
GROQ_API_KEY=your_groq_api_key
```

**Important:** Never upload your `.env` file or API keys to GitHub.

### 6. Run the Application

```bash
python app.py
```

Open the application in your browser:

```text
http://127.0.0.1:5000
```

---

## 📁 Project Structure

```text
TravelAI/
│
├── app.py
├── requirements.txt
├── .gitignore
│
├── data/
│   └── destinations.json
│
├── static/
│   └── css/
│       └── style.css
│
├── templates/
│   └── index.html
│
└── README.md
```

---

## ⚠️ Important Notes

- Crowd forecasts and destination safety scores are indicative estimates and should not be treated as authoritative real-time safety information.
- Train timetable samples may be displayed when external railway API access is unavailable. Always verify train timings through official railway sources.
- Weather forecasts depend on external weather data availability.
- SOS assistance provides location-sharing support and does not automatically contact emergency authorities.
- AI-generated travel recommendations may require independent verification.

---

## 🎓 Academic Project

**Project Name:** TravelAI — AI Multi-Agent Travel Planner  
**Project Type:** AI-Based Web Application  
**Domain:** Artificial Intelligence, Web Development, Travel Technology

Developed as a comprehensive academic project demonstrating AI-powered planning, web application development, external API integration, data visualization, and intelligent travel assistance.

---

## 👩‍💻 Developer

**Swapnika Mohanty**

- GitHub: [@Swapnika2229](https://github.com/Swapnika2229)
- LinkedIn: [Swapnika Mohanty](https://www.linkedin.com/in/swapnika-mohanty-15a337344/)

---

⭐ If you find this project interesting, consider giving the repository a star!
