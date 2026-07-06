# ResiliShield — Emergency Operations Center (EOC) & Computer-Aided Dispatch (CAD) Console

**Converting chaotic multilingual disaster telemetry into verified, actionable field dispatch orders in seconds.**

[![Live Demo on Vercel](https://img.shields.io/badge/Live%20Demo-resilishield.vercel.app-00C7B7?style=for-the-badge&logo=vercel)](https://resilishield.vercel.app)

---

## The Hook
When a severe typhoon or sudden flash flood strikes a dense metropolitan area like Metro Manila, seconds mean the difference between life and death. During crisis peak, traditional Emergency Operations Centers (EOCs) face operational paralysis—flooded by thousands of disjointed distress messages across multiple languages and dialects, while critical roads disappear underwater. 

**ResiliShield** is an autonomous 5-agent tactical command console powered by Google Gemini and LangGraph that eliminates command freeze, turning raw, unstructured distress chatter into precise, flood-safe rescue directives instantly.

---

## The Problem
In large-scale disaster response across the Asia-Pacific region, emergency response networks suffer from three critical bottlenecks:
1. **Information Overload & Language Barriers:** Distress calls flood in via social media, SMS, and emergency lines in Tagalog, English, Cebuano, and regional dialects, often mixed with slang and incomplete location details. Manual translation and logging delay response times by critical hours.
2. **Resource Misallocation:** Without real-time triage, specialized rescue units (e.g., motorized boats, paramedic teams, heavy evacuation buses) are frequently sent to low-priority incidents or assigned to terrain they cannot navigate.
3. **Hazardous Route Planning:** Standard GPS navigation fails during floods. Sending rescue units down inundated corridors without analyzing real-time water depths and road obstructions risks trapping first responders and losing vehicles.

---

## The Solution
**ResiliShield** replaces manual command bottlenecks with a sequential **5-Agent AI Coordination Network** that processes distress signals with military precision:

* **Step 1: Signal Interceptor** — Automatically detects dialects, translates distress text into clear English, and extracts location coordinates, headcount, and urgency indicators.
* **Step 2: Triage Commander** — Classifies the emergency (Medical, Evacuation, or Supply) and calculates a standardized priority rating (1–10) with defensive medical/life-safety triage logic.
* **Step 3: Logistics Director** — Evaluates active field unit inventory and matches optimal vehicles and response teams based on capacity, status, and proximity.
* **Step 4: Terrain Analyst** — Analyzes cartographic data and flood hazard maps to map out safe tactical corridors, calculating realistic travel ETAs and highlighting water-depth warnings.
* **Step 5: Adversarial Validator** — Acts as an automated red-team safety officer, rigorously evaluating the combined dispatch plan for safety flaws before issuing the final field directive.

### Dual Execution Architecture
ResiliShield is engineered for resilience under any infrastructure constraints:
* **Serverless Client Execution Mode (Zero Backend Needed):** If backend server infrastructure is offline or unreachable during a crisis, the console seamlessly transitions to 100% client-side execution. First responders simply input a Google Gemini API key directly into the console header, allowing the browser to execute the 5-agent reasoning pipeline directly against Google's API servers.
* **Dedicated Cloud / Local Backend Mode:** Connects to a high-performance Python FastAPI + LangGraph server for centralized coordination, persistent inventory logging, and multi-user telemetry tracking.

---

## What's Next
* **Live IoT Flood Sensor Integration:** Direct telemetry ingestion from automated river gauges and street-level water sensors to dynamically update routing hazard polygons in real-time.
* **SMS & Satellite Radio Telemetry Gateway:** Integration with LoRa mesh networks and satellite emergency beacons to receive distress signals from sectors with complete cellular blackouts.
* **Automated Dispatch Messaging:** Direct automated SMS/radio alerts broadcasted to assigned field rescue units with GPS routing links and victim briefs.
* **Multi-City & Regional APAC Expansion:** Scaling tactical map surfaces and inventory databases beyond Metro Manila to cover disaster-prone regions across the Philippines and Southeast Asia.

---

## Setup & Deployment Instructions

### Option A: Serverless Web Deployment (Easiest — Zero Backend Setup)
You can deploy or run the frontend console independently without running a backend server.

1. **Clone the Repository:**
   ```bash
   git clone https://github.com/charusui/ResiliShield.git
   cd ResiliShield/frontend
   ```
2. **Install Dependencies & Launch:**
   ```bash
   npm install
   npm run dev
   ```
3. **Run in Client Mode:**
   * Open `http://localhost:3000` in your browser.
   * Paste your [Google Gemini API Key](https://aistudio.google.com/app/apikey) into the **`GEMINI API KEY`** field in the top right header.
   * The console will switch to **`CLIENT EXECUTION MODE | STATUS: READY`** and execute all 5 agent workflows directly from the browser!
   * *Ready for instant public hosting on Vercel or GitHub Pages.*

---

### Option B: Full Local Development (FastAPI Backend + Next.js Frontend)

#### 1. Start the Python Backend Server
```bash
cd backend

# Copy environment example and configure your API key
copy .env.example .env
# Open .env and insert: GEMINI_API_KEY=your_api_key_here

# Install Python dependencies
pip install -r requirements.txt

# Launch the FastAPI uvicorn server
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
*The API Server will be available at `http://localhost:8000` (Interactive API docs at `/docs`).*

#### 2. Start the Next.js Frontend Console
In a second terminal window:
```bash
cd frontend

# Install Node dependencies
npm install

# Launch the development console
npm run dev
```
*Access the ResiliShield CAD Console at **`http://localhost:3000`**.*

---

## License & Credits
Built with Next.js, TypeScript, TailwindCSS, Leaflet, Python FastAPI, LangGraph, and Google Gemini Pro / Flash models.
