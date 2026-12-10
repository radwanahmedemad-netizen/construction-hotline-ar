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

PAGE = r"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>الخط الساخن - تجربة</title><style>
*{box-sizing:border-box}
body{font-family:system-ui,sans-serif;margin:0;background:#f3f4f6;display:flex;flex-direction:column;height:100dvh}
header{background:#0f766e;color:#fff;padding:12px 16px;display:flex;justify-content:space-between;align-items:center}
header b{font-size:16px}header small{opacity:.8;font-size:12px}
#log{flex:1;overflow:auto;padding:12px}
.m{max-width:85%;padding:10px 12px;margin:6px 0;border-radius:14px;line-height:1.7;white-space:pre-wrap;font-size:17px}
.a{background:#fff;border:1px solid #e5e7eb}.u{background:#ccfbf1;margin-inline-start:auto}
#status{min-height:46px;display:flex;align-items:center;justify-content:center;gap:10px;font-size:16px;color:#334155;background:#e2e8f0;transition:.2s}
#status.listening{background:#fee2e2;color:#991b1b}
#status.thinking{background:#fef3c7;color:#92400e}
#status.speaking{background:#dbeafe;color:#1e40af}
.dot{width:12px;height:12px;border-radius:50%;background:#94a3b8;display:none}
#status.listening .dot{display:block;background:#dc2626;animation:pulse 1s infinite}
#status.thinking .dot{display:block;background:#d97706;animation:pulse 1.4s infinite}
#status.speaking .dot{display:block;background:#2563eb;animation:pulse .6s infinite}
@keyframes pulse{0%{transform:scale(.7);opacity:.6}50%{transform:scale(1.4);opacity:1}100%{transform:scale(.7);opacity:.6}}
#timer{font-variant-numeric:tabular-nums;font-weight:bold}
form{display:flex;gap:8px;padding:10px;background:#fff;border-top:1px solid #e5e7eb;align-items:center}
input{flex:1;font-size:17px;padding:12px;border:1px solid #d1d5db;border-radius:10px;min-width:0}
button{font-size:16px;border:0;border-radius:50px;color:#fff;cursor:pointer}
#send{background:#0f766e;padding:12px 18px}
#mic{background:#475569;width:56px;height:56px;font-size:24px;flex:none}
#mic.rec{background:#dc2626;box-shadow:0 0 0 0 rgba(220,38,38,.7);animation:ring 1.2s infinite}
@keyframes ring{0%{box-shadow:0 0 0 0 rgba(220,38,38,.6)}100%{box-shadow:0 0 0 18px rgba(220,38,38,0)}}
button:disabled,input:disabled{opacity:.5;cursor:not-allowed}
#hint{font-size:12px;color:#64748b;text-align:center;padding:2px 0 8px;background:#fff}
</style></head><body>
<header><b>الخط الساخن لمواقع التشييد</b><small>تجربة، بيانات خيالية</small></header>
<div id="log"></div>
<div id="status" class="idle"><span class="dot"></span><span id="label">جاهز</span><span id="timer"></span></div>
<form id="f"><button type="button" id="mic" aria-label="تسجيل صوتي">🎤</button>
<input id="t" autocomplete="off" placeholder="اكتب أو اضغط الميكروفون وتكلم"><button id="send">إرسال</button></form>
<div id="hint">اضغط الميكروفون وتكلم، واضغطه تاني لما تخلص</div>
<script>
const K=new URLSearchParams(location.search).get('k')||'';
const sid=Math.random().toString(36).slice(2);
const log=document.getElementById('log'),t=document.getElementById('t'),st=document.getElementById('status'),
 label=document.getElementById('label'),timer=document.getElementById('timer'),mic=document.getElementById('mic'),sendBtn=document.getElementById('send');
let state='idle',tick=null,t0=0,rec=null,busy=false;
function setState(s,txt){state=s;st.className=s;label.textContent=txt;
 const lock=(s==='thinking');t.disabled=lock;sendBtn.disabled=lock;mic.disabled=lock;
 mic.classList.toggle('rec',s==='listening');mic.textContent=s==='listening'?'⏹':'🎤';
 clearInterval(tick);timer.textContent='';
 if(s==='listening'){t0=Date.now();tick=setInterval(()=>{const n=Math.floor((Date.now()-t0)/1000);timer.textContent=String(Math.floor(n/60)).padStart(2,'0')+':'+String(n%60).padStart(2,'0')},250)}}
function add(c,x){const d=document.createElement('div');d.className='m '+c;d.textContent=x;log.appendChild(d);log.scrollTop=log.scrollHeight;return d}
function say(x){try{if(!window.speechSynthesis){setState('idle','جاهز');return}
 const u=new SpeechSynthesisUtterance(x);u.lang='ar-SA';u.onstart=()=>setState('speaking','الوكيل بيتكلم...');
 u.onend=u.onerror=()=>setState('idle','جاهز');speechSynthesis.cancel();speechSynthesis.speak(u)}catch(e){setState('idle','جاهز')}}
const GREETING=__GREETING__;
let hist=JSON.parse(localStorage.getItem('hist')||'[]');
if(hist.length){hist.forEach(h=>add(h.role=='user'?'u':'a',h.text))}else{add('a',GREETING)}
function save(){localStorage.setItem('hist',JSON.stringify(hist.slice(-40)))}
async function send(x){
 try{speechSynthesis.cancel()}catch(e){}
 add('u',x);const w=add('a','...');setState('thinking','الوكيل بيفكر...');
 const prior=hist.slice();
 for(let i=0;i<4;i++){
  try{const r=await fetch('/api/chat?k='+encodeURIComponent(K),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sid,text:x,history:prior})});
   const j=await r.json();
   if(j.reply){w.textContent=j.reply;hist.push({role:'user',text:x},{role:'model',text:j.reply});save();say(j.reply);return}
   w.textContent=j.error||'خطأ';setState('idle','جاهز');return
  }catch(e){w.textContent='إعادة الاتصال... ('+(i+1)+')';await new Promise(r=>setTimeout(r,2000))}
 }
 w.textContent='تعذر الاتصال. افتح الرابط من جديد.';setState('idle','جاهز')}
document.getElementById('f').onsubmit=e=>{e.preventDefault();if(state==='thinking')return;const x=t.value.trim();if(x){t.value='';send(x)}};
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
mic.onclick=()=>{
 if(state==='listening'){try{rec.stop()}catch(e){}return}
 if(!SR){setState('idle','المتصفح ده مش بيدعم التسجيل الصوتي، اكتب بدل كده');return}
 try{speechSynthesis.cancel()}catch(e){}
 rec=new SR();rec.lang='ar-EG';rec.interimResults=true;rec.continuous=false;
 let final='',interim='',gotAny=false;
 rec.onstart=()=>setState('listening','بسمعك... اتكلم');
 rec.onresult=e=>{gotAny=true;interim='';for(let i=e.resultIndex;i<e.results.length;i++){const r=e.results[i];if(r.isFinal)final+=r[0].transcript;else interim+=r[0].transcript}
  t.value=(final+interim).trim()};
 rec.onerror=e=>{const m={'not-allowed':'اسمح للمتصفح باستخدام الميكروفون','no-speech':'مسمعتش حاجة، جرب تاني','audio-capture':'مفيش ميكروفون شغال'}[e.error]||('خطأ في التسجيل: '+e.error);setState('idle',m)};
 rec.onend=()=>{if(state!=='listening')return;const x=(final||t.value).trim();
  if(x){t.value='';send(x)}else setState('idle','مسمعتش حاجة، جرب تاني')};
 try{rec.start()}catch(e){setState('idle','تعذر بدء التسجيل')}};
</script></body></html>
"""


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
    history = body.get("history") if isinstance(body.get("history"), list) else []
    history = [
        {"role": str(h.get("role")), "text": str(h.get("text"))[:1000]}
        for h in history[-40:] if isinstance(h, dict)
    ]
    # after a server restart the sid is unknown: rebuild the conversation from the client's history
    chat = _chats.get(sid) or _chats.setdefault(sid, _backend().new_chat(history))
    return {"reply": await reply_for(chat, text)}
