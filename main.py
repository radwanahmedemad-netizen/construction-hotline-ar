"""
Construction Site Hotline - Arabic voice agent
Built on the official Twilio Conversation Relay + Gemini starter kit
(https://github.com/rishabkumar7/twilio-cr-gemini-python), adapted for an
Arabic construction-site hotline.

Flow: a site engineer calls, gives a spoken status update, the agent asks
for the action owner and the deadline, reads the note back for confirmation,
and saves a structured action note (fictional data only).

Credentials are read from the environment (.env) only when the server starts,
so the app imports and tests run without Twilio or Google credentials.
"""

import asyncio
import base64
import hashlib
import hmac
import json
import os
import secrets
from xml.sax.saxutils import quoteattr

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect

from llm import get_backend
from prompts import WELCOME_GREETING

load_dotenv()

PORT = int(os.getenv("PORT", "8080"))
LANGUAGE = os.getenv("CR_LANGUAGE", "ar-SA")
VOICE = os.getenv("CR_VOICE", "ar-XA-Chirp3-HD-Charon")
FALLBACK_REPLY = "عذراً، حصلت مشكلة بسيطة. ممكن تعيد آخر جملة؟"

app = FastAPI()

from webchat import router as chat_router  # noqa: E402

app.include_router(chat_router)
backend = None  # created lazily so imports never need credentials
sessions = {}  # CallSid -> chat


def _backend():
    global backend
    if backend is None:
        backend = get_backend()
    return backend


def _ws_url(request: Request) -> str:
    domain = os.getenv("NGROK_URL") or request.headers.get("host", "")
    domain = domain.replace("https://", "").replace("http://", "").strip("/")
    token = os.getenv("WS_TOKEN")
    return f"wss://{domain}/ws" + (f"?t={token}" if token else "")


def twilio_signature(auth_token: str, url: str, params: dict) -> str:
    """Twilio request signature: base64(HMAC-SHA1(token, url + sorted key+value pairs))."""
    data = url + "".join(f"{k}{params[k]}" for k in sorted(params))
    digest = hmac.new(auth_token.encode(), data.encode(), hashlib.sha1).digest()
    return base64.b64encode(digest).decode()


def _public_url(request: Request) -> str:
    """The URL Twilio called, rebuilt behind ngrok/proxies."""
    host = os.getenv("NGROK_URL") or request.headers.get("host", "")
    host = host.replace("https://", "").replace("http://", "").strip("/")
    return f"https://{host}{request.url.path}"


def build_twiml(ws_url: str) -> str:
    """TwiML that opens a Conversation Relay WebSocket (ar-SA, Google Chirp3 voice)."""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <ConversationRelay
      url={quoteattr(ws_url)}
      welcomeGreeting={quoteattr(WELCOME_GREETING)}
      language={quoteattr(LANGUAGE)}
      ttsProvider="Google"
      voice={quoteattr(VOICE)}
      transcriptionProvider="Deepgram"
      speechModel="nova-3-general" />
  </Connect>
</Response>"""


@app.get("/health")
async def health():
    return {"ok": True}


@app.post("/twiml")
async def twiml_endpoint(request: Request):
    # If TWILIO_AUTH_TOKEN is set, only accept requests really signed by Twilio.
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    if auth_token:
        form = dict((await request.form()).items())
        expected = twilio_signature(auth_token, _public_url(request), form)
        given = request.headers.get("x-twilio-signature", "")
        if not hmac.compare_digest(expected, given):
            return Response(status_code=403, content="invalid signature")
    return Response(content=build_twiml(_ws_url(request)), media_type="text/xml")


async def reply_for(chat, user_prompt: str) -> str:
    """Run the (blocking) LLM call off the event loop; never let a failure kill the call."""
    try:
        text = await asyncio.to_thread(chat.send, user_prompt)
        return text or FALLBACK_REPLY
    except Exception as exc:  # network, quota, safety block
        print(f"LLM error: {exc!r}")
        return FALLBACK_REPLY


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Real-time text exchange with Conversation Relay."""
    # If WS_TOKEN is set, the TwiML puts it in the URL; reject sockets without it.
    ws_token = os.getenv("WS_TOKEN")
    if ws_token and not secrets.compare_digest(
        websocket.query_params.get("t", ""), ws_token
    ):
        await websocket.close(code=1008)
        return
    await websocket.accept()
    call_sid = None
    try:
        while True:
            message = json.loads(await websocket.receive_text())
            kind = message.get("type")

            if kind == "setup":
                call_sid = message["callSid"]
                print(f"Setup for call: {call_sid}")
                sessions[call_sid] = _backend().new_chat()

            elif kind == "prompt":
                chat = sessions.get(call_sid)
                if chat is None:
                    print(f"Error: prompt for unknown call_sid {call_sid}")
                    continue
                user_prompt = message.get("voicePrompt", "")
                print(f"Caller said: {user_prompt}")
                reply = await reply_for(chat, user_prompt)
                await websocket.send_text(
                    json.dumps({"type": "text", "token": reply, "last": True},
                               ensure_ascii=False)
                )
                print(f"Agent said: {reply}")

            elif kind == "interrupt":
                print(f"Caller interrupted during call {call_sid}.")

            elif kind == "error":
                print(f"Conversation Relay error: {message.get('description')}")

            else:
                print(f"Unknown message type: {kind}")
    except WebSocketDisconnect:
        print(f"WebSocket closed for call {call_sid}")
    finally:
        sessions.pop(call_sid, None)


if __name__ == "__main__":
    if not os.getenv("NGROK_URL"):
        print("Note: NGROK_URL not set; the WebSocket URL will come from the request Host header.")
    print(f"Starting server on port {PORT}")
    uvicorn.run(app, host="0.0.0.0", port=PORT)
