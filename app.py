import streamlit as st
import requests
import os
from groq import Groq

# ---------------- PAGE CONFIG ----------------
st.set_page_config(page_title="AI Farmer Advisory", layout="centered")

# ---------------- API KEYS ----------------
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")

# ---------------- FUNCTIONS ----------------
def pincode_to_latlon(pincode):
    try:
        url = f"https://nominatim.openstreetmap.org/search?format=json&q={pincode},India"
        r = requests.get(url, headers={"User-Agent": "farmer-app"}, timeout=10).json()
        if not r:
            return None
        return float(r[0]["lat"]), float(r[0]["lon"])
    except:
        return None

def reverse_geocode(lat, lon):
    try:
        url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}"
        r = requests.get(url, headers={"User-Agent": "farmer-app"}, timeout=10).json()
        addr = r.get("address", {})
        return {
            "village": addr.get("village", addr.get("town", "Unknown")),
            "district": addr.get("county", addr.get("city", "Unknown")),
            "state": addr.get("state", "Unknown")
        }
    except:
        return {"village": "Unknown", "district": "Unknown", "state": "Unknown"}

def get_weather(lat, lon):
    try:
        url = (
            f"https://api.openweathermap.org/data/2.5/weather?"
            f"lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric"
        )
        r = requests.get(url, timeout=10).json()

        # 🔒 SAFE CHECK — PREVENTS KeyError
        if not isinstance(r, dict):
            return None, "Weather unavailable"

        if r.get("cod") != 200:
            return None, r.get("message", "Weather unavailable")

        if "main" not in r or "weather" not in r:
            return None, "Weather unavailable"

        return r["main"]["temp"], r["weather"][0]["description"]

    except:
        return None, "Weather unavailable"

# ---------------- UI ----------------
st.title("🌾 AI Farmer Decision Support System")
st.caption("Pincode → Auto Location → Auto Weather → AI Advisory")

language = st.selectbox("🌐 Language", ["English", "Hindi", "Telugu"])
pincode = st.text_input("📍 Enter Area Pincode")

lat = lon = None
location = {}
temperature = None
weather = None

if pincode:
    data = pincode_to_latlon(pincode)
    if data:
        lat, lon = data
        location = reverse_geocode(lat, lon)
        temperature, weather = get_weather(lat, lon)

        st.success(
            f"📌 {location['village']}, {location['district']}, {location['state']}"
        )
        st.info(f"📐 Latitude: {lat} | Longitude: {lon}")

        if temperature is not None:
            st.info(f"🌡 Temperature: {temperature} °C | 🌦 Weather: {weather}")
        else:
            st.warning(f"⚠️ Weather not available yet: {weather}")
    else:
        st.error("❌ Invalid pincode or network issue")

crop = st.text_input("🌱 Crop Name (optional)")

stage = st.selectbox(
    "🌿 Crop Growth Stage",
    ["Seedling", "Vegetative", "Flowering", "Fruiting", "Harvest"]
)

query = st.text_area("❓ Farmer Problem / Question")

# ---------------- PROMPT ----------------
def build_prompt():
    return f"""
You are an AI-powered Agricultural Decision Support Assistant for Indian farmers.

Language: {language}
Location: {location.get('district')}, {location.get('state')}
Temperature: {temperature if temperature else "Not available"} °C
Weather: {weather}
Crop: {crop if crop else "Not specified"}
Growth Stage: {stage}

Give:
- Brief bullet points
- Practical Indian farming advice
- Crop stage care
- Climate suitability

Include:
1. Step-by-step solution
2. Dosage / timing
3. Precautions
4. Confidence level
5. AI Validation ✔

Question:
{query}
"""

# ---------------- AI RESPONSE ----------------
if st.button("🤖 Get AI Advice"):
    if not pincode or not query:
        st.warning("⚠️ Please enter pincode and question")
    else:
        with st.spinner("Analyzing..."):
            response = groq_client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": build_prompt()}],
                temperature=0.3
            )

        answer = response.choices[0].message.content
        st.success("✅ Advisory Generated")
        st.write(answer)

        # ---------------- VOICE ----------------
        st.markdown("### 🔊 Read Aloud")
        st.components.v1.html(f"""
        <script>
        function speak() {{
            let text = `{answer.replace("`","")}`.replace(/\\n/g," ");
            let parts = text.match(/[^.!?]+[.!?]*/g);
            let i = 0;

            function next() {{
                if (i < parts.length) {{
                    let msg = new SpeechSynthesisUtterance(parts[i]);
                    msg.lang = "{'hi-IN' if language=='Hindi' else 'te-IN' if language=='Telugu' else 'en-IN'}";
                    msg.rate = 0.9;
                    msg.onend = next;
                    speechSynthesis.speak(msg);
                    i++;
                }}
            }}
            speechSynthesis.cancel();
            next();
        }}
        </script>

        <button onclick="speak()" style="
            padding:10px;
            font-size:16px;
            background:#2e7d32;
            color:white;
            border:none;
            border-radius:6px;
        ">🔊 Read Aloud</button>
        """, height=120)
