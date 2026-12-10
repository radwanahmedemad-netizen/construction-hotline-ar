# خط الموقع الساخن - Construction Site Hotline (Arabic Voice AI)

An Arabic voice AI hotline for construction sites, built for the **Twilio Voice AI Hackathon (Track 1: The Voice AI Agent)**.

A site engineer calls the hotline and gives a spoken status update. The agent asks who owns the action and what the deadline is, reads the note back for confirmation, and saves a structured action note. All project data is fictional (demo project: برج الواجهة).

## How it works

1. A call comes into a Twilio number. Twilio requests `POST /twiml`.
2. The app returns TwiML that opens a **Conversation Relay** WebSocket to `/ws` (Arabic: `language="ar-SA"`, Google TTS voice `ar-XA-Chirp3-HD-Charon`).
3. Twilio handles speech-to-text, text-to-speech, and interruptions. The app exchanges text with **Google Gemini** (`gemini-3.5-flash-lite`, override with `GEMINI_MODEL`) over the WebSocket.
4. Gemini uses tool calling: `get_project_info` (fictional site data), `save_action_note` (confirmed action notes, also appended to `action_notes.jsonl`), and `list_open_actions`.

Built on the official hackathon starter kit: [twilio-cr-gemini-python](https://github.com/rishabkumar7/twilio-cr-gemini-python) (Gemini + Conversation Relay, from the [Twilio resources page](https://twilio.devpost.com/resources)).

## Architecture

```mermaid
flowchart LR
  A[Caller, Arabic] --> B[Twilio number]
  B --> C[Conversation Relay: STT + TTS + barge-in]
  C -- WebSocket text --> D[FastAPI server: main.py]
  D --> E[Gemini 2.5 Flash]
  E --> F[tools.py: get_project_info / save_action_note / list_open_actions]
  F --> G[(site_data.py + action_notes.jsonl)]
```

## Prerequisites

- Python 3.10+
- An **upgraded** Twilio account (the free trial does not include Conversation Relay). The hackathon gives a $25 promo code.
- A Twilio number with voice capability.
- A free Google AI API key from [Google AI Studio](https://aistudio.google.com/app/apikey).
- [ngrok](https://ngrok.com/) for local development.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then fill in GOOGLE_API_KEY and NGROK_URL
```

## Run

```bash
ngrok http 8080        # in one terminal; copy the https forwarding domain into .env
python main.py         # in another terminal
```

In the Twilio Console, set your phone number's voice webhook ("A CALL COMES IN") to `https://<your-ngrok-domain>/twiml`, then call the number and speak Arabic.

## Project structure

- `main.py` - FastAPI server, `/twiml` endpoint, WebSocket handler, Gemini integration, Arabic system prompt.
- `tools.py` - Gemini tools: project info lookup, action note saving, open actions listing.
- `site_data.py` - fictional project data (areas, crews, progress).
- `action_notes.jsonl` - created at runtime, one saved action note per line.

## Cost notes

- Twilio promo credit covers Twilio usage only (voice minutes, phone number). Gemini API via AI Studio has a free tier. Set spending limits and keep test calls short.
- Never commit `.env` or any API keys. See `.gitignore`.

## Test without Twilio or an API key

```bash
pytest -q                       # TwiML + full simulated call over the WebSocket (offline backend)
python simulate.py --offline    # type a call in the terminal
python simulate.py              # same, against real Gemini (needs GOOGLE_API_KEY)
```

Credentials (`GOOGLE_API_KEY`, `NGROK_URL`, Twilio webhook) are read from `.env` at runtime only; nothing is hard-coded.

## Web chat (no Twilio needed)

Set `CHAT_TOKEN` in `.env`, run `python main.py`, open `/chat?k=<CHAT_TOKEN>`. Arabic RTL page that uses the same Gemini pipeline and tools as the phone call, with optional mic input and read-aloud. Rate limited (`CHAT_MAX_PER_HOUR`, default 120). Expose it with `cloudflared tunnel --url http://127.0.0.1:8080` if you want to open it from a phone.
