# Booking Agent AI 🏨

A premium, fully responsive web application and embeddable floating chat widget featuring an AI Stay Concierge, secure mock payment gateway integrations, automated room upgrades, calendar sync generation, and a Human-in-the-Loop takeover dashboard.

---

## 🌟 Key Features

1. **AI Stay Planner & Chatbot**:
   - Analyzes real-time hotel room availability.
   - Collects user preferences and initiates bookings dynamically.
   - Detects complex queries (e.g., group deals, pet policy questions, manager requests) and triggers a **Human Handoff**.

2. **Automated Upgrades & Cancellations**:
   - **Cancellations**: Guests can cancel reservations via the chat widget. The system updates room inventory, logs the cancellation, and removes calendar events.
   - **Upgrades**: Analyzes available inventory and automatically upgrades eligible bookings to premium rooms free of charge.

3. **Interactive Checkout & Secure Payments**:
   - Integrates secure payment interfaces directly inside the chat bubbles.
   - Validates card inputs, tokenizes transaction requests, and processes mock transactions safely.

4. **iCalendar Sync (.ics) Integration**:
   - Generates RFC 5545 compliant `.ics` calendar invitation payloads.
   - Simulates invitation triggers to guests and hotel admins upon booking or upgrades.
   - Downloadable directly from the guest widget for live local testing.

5. **Human-in-the-Loop (HITL) Dashboard**:
   - A dedicated staff operations hub allowing concierge agents to monitor all guest-bot chats.
   - Displays real-time room inventories.
   - A live queue notifies staff when a customer needs human assistance.
   - Staff can type messages directly, talk to guests in real-time, execute manual upgrades/cancellations, and resolve tickets (handing control back to the AI).

---

## 📁 Project Structure

```text
booking-agent/
├── backend/
│   ├── __init__.py
│   ├── agent.py             # Chatbot parser, upgrade/cancel intelligence
│   ├── calendar_service.py  # RFC 5545 iCalendar (.ics) invite generator
│   ├── database.py          # In-memory mock database & sessions state
│   ├── main.py              # FastAPI endpoints & static files router
│   └── payment_service.py   # Secure card validator and receipt tokens
├── frontend/
│   ├── dashboard.css        # Operations panel styles
│   ├── dashboard.html       # Operations panel HTML
│   ├── dashboard.js         # Operations panel client-side controller
│   ├── index.html           # Guest booking portal
│   ├── index.js             # Guest booking portal controller
│   ├── style.css            # Guest portal styles
│   ├── widget.css           # Chat widget slide-in styling
│   └── widget.js            # Embeddable chat widget script logic
├── README.md                # Project documentation
└── requirements.txt         # Python package dependencies
```

---

## 🚀 Getting Started

### 1. Install Dependencies
Make sure you have Python 3.8+ installed. Run the following command inside the root folder:

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Keys (Optional)
Before launching the server, you can configure your API keys to enable live LLM agent orchestration:

*   **OpenRouter API (Default)**: Uses the `gpt-oss-120b:free` Mixture-of-Experts model:
    ```bash
    export OPENROUTER_API_KEY="your_openrouter_api_key"
    ```
*   **Google Gemini API (Fallback)**: Uses `gemini-1.5-flash`:
    ```bash
    export GEMINI_API_KEY="your_gemini_api_key"
    ```

*If neither key is exported, the server automatically defaults to the high-fidelity **Mock Agent Mode** so you can demo the checkout cards and concierge routing key-free.*

### 3. Start the FastAPI Server
Launch the server using Uvicorn:

```bash
python3 -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```


### 3. Open the Application
Navigate to the following URLs in your web browser:
- **Guest Portal (with floating chat widget)**: [http://localhost:8000](http://localhost:8000)
- **Staff/Concierge Operations Hub**: [http://localhost:8000/dashboard.html](http://localhost:8000/dashboard.html)

---

## 💡 How to Demo & Test

1. **Book a stay**: Open the guest portal, select a resort from the homepage, and click **Reserve via AI Assistant**. The widget will open and display the interactive reservation checkout card. Fill out guest info, enter card credentials, and press **Pay & Confirm**.
2. **Download Calendar Invite**: Upon confirmation, a green booking receipt will appear. Click the **Add to Calendar (.ics)** button to download and inspect the calendar invite structure.
3. **Request an Upgrade**: In the chat input, type: `"Can I get an upgrade for BK-XXXXXX"` (using your booking reference). The AI will automatically look for premium rooms and apply a free upgrade.
4. **Trigger Handoff (Human-in-the-Loop)**: In the guest chat, type: `"I want to speak with a human"` or mention a complex query like `"Is the wallpaper blue?"`. The widget status will change to "Live Support".
5. **Takeover Chat**: Open the **Staff Dashboard** in a second window. You will see an alert and the active chat session in the **Live Support Queue**. Click the session to review history, text back to the guest, and click **Handback to AI Bot** once done!

---

## 🛠️ Testing with Google Agent Development Kit (ADK)

We've integrated Google's **Agent Development Kit (ADK)** framework. This allows you to inspect, verify, and run Aether's tools programmatically.

### Run Verification Script
To verify the ADK package import and check local tool definitions, run:
```bash
python3 backend/test_adk.py
```

### Run the Agent via ADK CLI (Interactive)
Google's ADK allows you to run your agent interactively directly from your terminal:
```bash
adk run backend/test_adk.py
```

### Launch the ADK Web UI
To visualize, debug, and trace the agent's reasoning process:
```bash
adk web backend/
```
Once started, open `http://localhost:8000` (or the port specified by the CLI) to interact with the ADK UI.

