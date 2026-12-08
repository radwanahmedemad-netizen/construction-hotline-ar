"""
Construction Site Hotline - Arabic voice agent
Built on the official Twilio Conversation Relay + Gemini starter kit
(https://github.com/rishabkumar7/twilio-cr-gemini-python), adapted for an
Arabic construction-site hotline.

Flow: a site engineer calls, gives a spoken status update, the agent asks
for the action owner and the deadline, reads the note back for confirmation,
and saves a structured action note (fictional data only).
"""

import os
import json
import uvicorn
from google import genai
from google.genai import types
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from dotenv import load_dotenv

from tools import get_project_info, save_action_note, list_open_actions

# Load environment variables from .env file
load_dotenv()

# --- Configuration ---
PORT = int(os.getenv("PORT", "8080"))
DOMAIN = os.getenv("NGROK_URL")
if not DOMAIN:
    raise ValueError("NGROK_URL environment variable not set.")
WS_URL = f"wss://{DOMAIN}/ws"

# Arabic welcome greeting, spoken as soon as the call connects.
WELCOME_GREETING = (
    "أهلاً بك في الخط الساخن لموقع برج الواجهة. "
    "أنا المساعد الصوتي للموقع. قولي آخر تحديث عندك، "
    "وهسجله وأطلع لك ملاحظة إجراء جاهزة."
)

# System prompt for Gemini. Written in simple spoken Arabic so the model
# answers in Arabic and stays on task.
SYSTEM_PROMPT = """أنت مساعد صوتي لخط ساخن في موقع تشييد. المتصل مهندس موقع بيتصل عشان يديك تحديث عن سير العمل.

قواعد المحادثة:
1. اتكلم دايماً بالعربي الفصيح البسيط، وبجمل قصيرة تنفع تتقال في التليفون.
2. دورك إنك تستلم تحديث الحالة من المهندس، وبعدها تسأله سؤالين بالترتيب: مين المسؤول عن تنفيذ الإجراء؟ وإيه الموعد النهائي؟
3. لو المهندس ذكر المسؤول أو الموعد من نفسه، متسألوش تاني، أكدله المعلومة بس.
4. لما تجمع التحديث والمسؤول والموعد، اقرأ الملاحظة كاملة للمهندس عشان يأكدها قبل الحفظ.
5. بعد ما المهندس يأكد، استخدم أداة save_action_note عشان تحفظ ملاحظة الإجراء، وقوله إنها اتحفظت ورقمها.
6. لو سألك عن معلومات المشروع (مناطق العمل، فرق العمل، نسب الإنجاز) استخدم أداة get_project_info. ممنوع تخترع أرقام من عندك.
7. لو سألك عن الإجراءات المفتوحة استخدم أداة list_open_actions.
8. كل الأرقام اكتبها بالكلمات، مثلاً قول خمسة وعشرين مش 25.
9. ممنوع تستخدم رموز أو نجوم أو إيموجي، لأن كلامك هيتحول لصوت.
10. لو المهندس قاطعك أو غير رأيه، اسمع الجديد وعدل الملاحظة.
11. لو المهندس خلص، ودعه بشكل مختصر وقوله إن الملاحظة هتتوزع على فريق المشروع.

كل بيانات المشروع اللي عندك خيالية ولمشروع تجريبي اسمه برج الواجهة. لو حد سألك عن مشروع حقيقي أو شركة حقيقية، وضح إن ده نموذج تجريبي ببيانات وهمية."""

# --- Gemini API Initialization ---
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY environment variable not set.")

client = genai.Client(api_key=GOOGLE_API_KEY)

# Active chat sessions, keyed by Twilio CallSid
sessions = {}

app = FastAPI()


def gemini_response(chat_session, user_prompt):
    """Get a response from the Gemini API."""
    response = chat_session.send_message(user_prompt)
    return response.text


@app.post("/twiml")
async def twiml_endpoint():
    """Return TwiML telling Twilio to open a Conversation Relay WebSocket.

    language=ar-SA sets both transcription and TTS language.
    ttsProvider=Google with an ar-XA Chirp3 HD voice for natural Arabic.
    """
    xml_response = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <ConversationRelay
      url="{WS_URL}"
      welcomeGreeting="{WELCOME_GREETING}"
      language="ar-SA"
      ttsProvider="Google"
      voice="ar-XA-Chirp3-HD-Charon"
      transcriptionProvider="Deepgram"
      speechModel="nova-3-general" />
  </Connect>
</Response>"""
    return Response(content=xml_response, media_type="text/xml")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time text exchange with Conversation Relay."""
    await websocket.accept()
    call_sid = None

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            if message["type"] == "setup":
                call_sid = message["callSid"]
                print(f"Setup for call: {call_sid}")
                sessions[call_sid] = client.chats.create(
                    model="gemini-2.5-flash",
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        tools=[get_project_info, save_action_note, list_open_actions],
                    ),
                )

            elif message["type"] == "prompt":
                if not call_sid or call_sid not in sessions:
                    print(f"Error: prompt for unknown call_sid {call_sid}")
                    continue

                user_prompt = message["voicePrompt"]
                print(f"Caller said: {user_prompt}")

                chat_session = sessions[call_sid]
                response_text = gemini_response(chat_session, user_prompt)

                await websocket.send_text(
                    json.dumps({
                        "type": "text",
                        "token": response_text,
                        "last": True,
                    })
                )
                print(f"Agent said: {response_text}")

            elif message["type"] == "interrupt":
                # Caller barged in; the next prompt carries the new speech.
                print(f"Caller interrupted during call {call_sid}.")

            else:
                print(f"Unknown message type: {message['type']}")

    except WebSocketDisconnect:
        print(f"WebSocket closed for call {call_sid}")
        if call_sid in sessions:
            sessions.pop(call_sid)
            print(f"Cleared session for call {call_sid}")


if __name__ == "__main__":
    print(f"Starting server on port {PORT}")
    print(f"WebSocket URL for Twilio: {WS_URL}")
    uvicorn.run(app, host="0.0.0.0", port=PORT)
