"""Minimal Arabic RTL web chat that uses the same LLM pipeline as the phone call.

Enable by setting CHAT_TOKEN; open /chat?k=<CHAT_TOKEN>. Text in, text out
(plus optional browser mic and read-aloud). For demos and testing without Twilio.
"""

import os
import secrets
import time

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse

from prompts import WELCOME_GREETING

router = APIRouter()
_chats = {}  # sid -> chat
_hits = []  # timestamps, simple global rate limit
MAX_PER_HOUR = int(os.getenv("CHAT_MAX_PER_HOUR", "120"))

PAGE = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>الخط الساخن - تجربة</title><style>
body{font-family:system-ui,sans-serif;margin:0;background:#f3f4f6;display:flex;flex-direction:column;height:100dvh}
header{background:#0f766e;color:#fff;padding:12px 16px;font-weight:bold}
#log{flex:1;overflow:auto;padding:12px}
.m{max-width:85%;padding:10px 12px;margin:6px 0;border-radius:12px;line-height:1.6;white-space:pre-wrap}
.a{background:#fff;border:1px solid #e5e7eb}.u{background:#ccfbf1;margin-inline-start:auto}
form{display:flex;gap:6px;padding:10px;background:#fff;border-top:1px solid #e5e7eb}
input{flex:1;font-size:16px;padding:10px;border:1px solid #d1d5db;border-radius:8px}
button{font-size:16px;padding:10px 14px;border:0;border-radius:8px;background:#0f766e;color:#fff}
#mic{background:#475569}
</style></head><body><header>الخط الساخن لمواقع التشييد (تجربة، بيانات خيالية)</header>
<div id="log"></div>
<form id="f"><input id="t" autocomplete="off" placeholder="اكتب تحديث الموقع...">
<button type="button" id="mic">🎤</button><button>إرسال</button></form>
<script>
const K=new URLSearchParams(location.search).get('k')||'';
const sid=Math.random().toString(36).slice(2);
const log=document.getElementById('log'),t=document.getElementById('t');
function add(c,x){const d=document.createElement('div');d.className='m '+c;d.textContent=x;log.appendChild(d);log.scrollTop=log.scrollHeight;return d}
function say(x){try{const u=new SpeechSynthesisUtterance(x);u.lang='ar-SA';speechSynthesis.cancel();speechSynthesis.speak(u)}catch(e){}}
add('a',__GREETING__);
async function send(x){add('u',x);const w=add('a','...');
 try{const r=await fetch('/api/chat?k='+encodeURIComponent(K),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sid,text:x})});
 const j=await r.json();w.textContent=j.reply||j.error||'خطأ';if(j.reply)say(j.reply)}catch(e){w.textContent='تعذر الاتصال'}}
document.getElementById('f').onsubmit=e=>{e.preventDefault();const x=t.value.trim();if(x){t.value='';send(x)}};
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
document.getElementById('mic').onclick=()=>{if(!SR){alert('المتصفح لا يدعم الإملاء الصوتي');return}
 const r=new SR();r.lang='ar-EG';r.onresult=e=>{const x=e.results[0][0].transcript;if(x)send(x)};r.start()};
</script></body></html>"""


def _ok(request: Request) -> bool:
    token = os.getenv("CHAT_TOKEN")
    return bool(token) and secrets.compare_digest(request.query_params.get("k", ""), token)


@router.get("/chat", response_class=HTMLResponse)
async def chat_page(request: Request):
    if not _ok(request):
        return HTMLResponse("not found", status_code=404)
    import json
    return HTMLResponse(PAGE.replace("__GREETING__", json.dumps(WELCOME_GREETING, ensure_ascii=False)))


@router.post("/api/chat")
async def chat_api(request: Request):
    from main import _backend, reply_for  # reuse the call pipeline

    if not _ok(request):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    now = time.time()
    _hits[:] = [h for h in _hits if now - h < 3600]
    if len(_hits) >= MAX_PER_HOUR:
        return JSONResponse({"error": "too many messages, try later"}, status_code=429)
    _hits.append(now)
    body = await request.json()
    sid, text = str(body.get("sid", ""))[:40], str(body.get("text", ""))[:1000]
    if not sid or not text.strip():
        return JSONResponse({"error": "empty"}, status_code=400)
    chat = _chats.get(sid) or _chats.setdefault(sid, _backend().new_chat())
    return {"reply": await reply_for(chat, text)}
