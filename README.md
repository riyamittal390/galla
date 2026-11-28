<div align="center">

# Galla · गल्ला · கல்லா

### The kirana notebook that listens: voice bahi-khata for Bharat's shops

**दुकान का बही-खाता, अब आपकी आवाज़ पर।**<br/>
**கடை கணக்கு நோட்டு, இப்போ உங்க குரல்ல.**

Hinglish · Tanglish · Agora Conversational AI · Murf Falcon · Agentic tool calling

</div>

---

Every kirana counter has a *galla*, the cash box (Hindi **गल्ला**, Tamil **கல்லா**), and a notebook full of *udhaar*.
**Galla** turns that notebook into a voice assistant. The shopkeeper just talks, the way they already do, and Galla records credit, updates stock, and gets the money back.

| हिंदी / Hinglish | தமிழ் / Tanglish |
|---|---|
| 🗣️ *"Ramesh ne do kilo chawal aur ek Surf liya, udhaar mein likh do"* | 🗣️ *"Murugan anna rendu kilo arisi, oru Surf vaanginaar, kanakku la ezhudhu"* |
| ✅ उधार लिखा, स्टॉक घटाया, कुल बाकी बताया | ✅ கணக்குல எழுதியது, ஸ்டாக் குறைத்தது, மொத்த பாக்கி சொன்னது |
| 🗣️ *"Ramesh ko reminder bhejo"* | 🗣️ *"Murugan ku reminder anuppu"* |
| 📲 ग्राहक को हिंदी में Telegram रिमाइंडर + UPI लिंक | 📲 வாடிக்கையாளருக்கு தமிழில் Telegram ரிமைண்டர் + UPI லிங்க் |
| 🗣️ *"Aaj ka hisaab batao"* | 🗣️ *"Innaiku kanakku sollu"* |
| 📊 आज का उधार, वसूली, कम स्टॉक | 📊 இன்றைய கடன், வசூல், குறைந்த ஸ்டாக் |

**बस बोलिए:** Galla उधार लिखेगा, स्टॉक अपडेट करेगा, और ग्राहक को उनकी भाषा में पेमेंट रिमाइंडर भेजेगा।<br/>
**சொன்னா போதும்:** Galla கணக்கு எழுதும், ஸ்டாக் அப்டேட் பண்ணும், வாடிக்கையாளருக்கு அவங்க மொழியிலேயே ரிமைண்டர் அனுப்பும்.

## How it works

1. **Speak:** the shopkeeper talks in Hinglish or Tanglish on the phone (Agora Conversational AI handles real-time voice and speech recognition).
2. **Understand:** regional product names are matched to the catalogue (*arisi* = *chawal* = चावल = rice), and a tool-calling agent works out what the shopkeeper wants.
3. **Act:** the agent records credit, deducts stock, checks balances, records payments and sends supplier reorders.
4. **Remind:** each customer gets a Telegram message **in their own language** with a UPI pay link, plus an automatic follow-up if unpaid.
5. **Restock:** when stock runs low Galla offers to order; the supplier gets a Telegram order with a **Confirm delivery** link, and confirming it adds the stock automatically (short deliveries supported).
6. **Close the loop:** the customer pays, the shopkeeper is alerted, the live dashboard turns green, and Galla speaks every confirmation in Murf Falcon's Hindi or Tamil voice.

Built for **Scaler × Flow: Build for Bharat** (*Livelihoods & Small Business*). Works out of the box with **zero API keys** using a built-in Hinglish/Tanglish NLU engine + Browser voice, and upgrades seamlessly to Agora Conversational AI + OpenAI + Murf Falcon + Telegram when keys are provided. Payments use a sandbox page plus a `upi://` deep link; no real money moves.

## Stack

| Layer | Tech |
|---|---|
| Backend | Python 3.11, FastAPI, httpx, SQLite (stdlib), built-in zero-key NLU fallback (`backend/local_nlu.py`), OpenAI SDK, agora-token-builder |
| Frontend | React 19 + Vite, Tailwind CSS v4, Motion (Framer Motion), lucide-react, agora-rtc-sdk-ng |
| Voice | Browser Web Speech API + zero-key local NLU (default with no keys), or Agora ConvoAI (ASR: ARES/Sarvam → `/llm` tool loop → Murf Falcon TTS) |
| Notifications | Telegram Bot API (dry-run mode when unconfigured) |

## Quick start with Docker Compose (zero API keys required)

```bash
docker compose up --build
```

Then open **http://localhost:8000**:
- `/` → Landing screen
- `/app` → Shopkeeper voice & text app (works immediately with zero keys via the local Hinglish/Tanglish NLU fallback, sample chips, or Chrome Browser voice)
- `/dashboard` → Live khata dashboard (click any customer row to inspect their itemized Khata Statement drawer, copy statement, or send reminders)
- `/pay/<id>` → Customer UPI sandbox pay page
- `/supply/<id>` → Supplier delivery confirmation page

## Local dev (optional)

```bash
# 1. backend deps (once)
uv venv --python 3.11 .venv && uv pip install -r requirements.txt --python .venv/bin/python
# 2. frontend build (once, and after UI changes)
cd web && npm install && npm run build && cd ..
# 3. optional: copy .env.example to .env and add Agora/OpenAI/Murf/Telegram keys
# 4. start (runs with zero keys too!)
.venv/bin/uvicorn backend.main:app --port 8000
```

**UI dev mode:** `cd web && npm run dev` → http://localhost:5173 (hot reload, proxies API to :8000).

## Keys (.env)

| Key | Where |
|---|---|
| `AGORA_APP_ID`, `AGORA_APP_CERT` | Agora Console → project (enable Conversational AI) |
| `AGORA_CUSTOMER_ID`, `AGORA_CUSTOMER_SECRET` | Agora Console → RESTful API |
| `MURF_API_KEY` | Murf API dashboard. Voices default to `hi-IN-karan` / `ta-IN-iniya` |
| `OPENAI_API_KEY` | OpenAI. Model `LLM_MODEL=gpt-4.1-mini` (any OpenAI-compatible endpoint via `LLM_BASE_URL`) |
| `TELEGRAM_BOT_TOKEN` | @BotFather |
| `TG_CHAT_SHOPKEEPER`, `TG_CHAT_CUSTOMER` | Send `/start` to the bot from each phone, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id` |
| `PUBLIC_URL` | your `https://….ngrok-free.app` URL |

Missing keys never crash the app: Telegram runs in dry-run (logged in the activity feed) and the app shows a "Setup pending" banner.

## Demo script (3 min)

1. Dashboard on projector, `/app` on phone 1, Telegram open on phone 2. Click **reset demo** on the dashboard footer first.
2. हिंदी: *"Ramesh ne do kilo chawal aur ek Surf liya, udhaar mein likh do"* → ledger + stock update live.
3. தமிழ்: *"Murugan anna rendu kilo arisi, oru Surf vaanginaar, kanakku la ezhudhu"* → ₹230 added, ₹1,180 due, Surf low → "order pannalama?"
4. *"Murugan ku reminder anuppu"* → phone 2 gets a Tamil Telegram message with a pay button; dashboard shows the follow-up countdown.
5. Tap **Pay** on phone 2 → dashboard celebration, Murugan turns green, shopkeeper gets a Telegram alert.
6. *"Aaj ka hisaab batao"* → spoken daily summary.

**Fallbacks:** if Agora fails on stage, switch *Engine → Browser voice* at the bottom of `/app` (Chrome speech recognition + same backend + Murf HTTP TTS). The sample-phrase chips and text box also send through the same tool loop.

## Where to change what

| Want to change… | File |
|---|---|
| Agent personality, reply language/script, tool descriptions | `backend/prompts.py` |
| Zero-key offline NLU fallback | `backend/local_nlu.py` |
| Add/modify a tool (business action) | `backend/tools.py` (+ schema in `prompts.py`) |
| Products, customers, aliases (seed data) | `backend/db.py` → `SEED_*` (then **reset demo**) |
| Regional-name matching / RAG retrieval | `backend/catalog.py` |
| ASR / TTS / LLM vendor config for the Agora agent | `backend/agent.py` → `_asr`, `_tts`, `_join_body` |
| Telegram → WhatsApp, message templates per language | `backend/notify.py` |
| Follow-up timing | `.env` `FOLLOWUP_DELAY_SECONDS`, `MAX_FOLLOWUPS`; logic in `backend/scheduler.py` |
| LLM provider/model | `.env` `OPENAI_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` |
| Romanised vs native-script replies | `.env` `REPLY_SCRIPT=latin|native` |
| Screens | `web/src/pages/ShopApp.jsx`, `Dashboard.jsx`, `Pay.jsx` |
| Colours / fonts | `web/src/index.css` (`@theme`) |

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/agent/start` `{lang}` | Start Agora ConvoAI agent, return RTC join info |
| POST | `/agent/stop` | Stop agent |
| POST | `/llm/{lang}/chat/completions` | OpenAI-compatible SSE endpoint Agora calls (tool loop inside) |
| POST | `/api/chat` `{message, lang}` | Same tool loop, JSON (text / browser-voice mode) |
| POST | `/api/tts` `{text, lang}` | Murf Falcon MP3 (browser-voice mode) |
| GET | `/api/state` | Ledger, stock, activity, conversation, numbers |
| GET/POST | `/api/customers/{id}/history` · `/api/customers/{id}/remind` | Itemized customer khata statement / trigger reminder |
| GET/POST | `/api/pay/{id}` · `/api/pay/{id}/confirm` | Sandbox pay page data / mark paid |
| GET/POST | `/api/supply/{id}` · `/api/supply/{id}/confirm` `{delivered_qty?}` | Supplier delivery page data / confirm delivery → restock |
| POST | `/api/reset` | Re-seed demo data |
