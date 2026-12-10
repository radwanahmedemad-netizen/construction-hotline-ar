// Cloudflare Worker version of the web chat demo (same prompt/tools as the phone hotline).
// Secrets: GOOGLE_API_KEY, CHAT_TOKEN. Fictional data only.
const PAGE = "<!doctype html><html lang=\"ar\" dir=\"rtl\"><head><meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n<title>الخط الساخن - تجربة</title><style>\n*{box-sizing:border-box}\nbody{font-family:system-ui,sans-serif;margin:0;background:#f3f4f6;display:flex;flex-direction:column;height:100dvh}\nheader{background:#0f766e;color:#fff;padding:12px 16px;display:flex;justify-content:space-between;align-items:center}\nheader b{font-size:16px}header small{opacity:.8;font-size:12px}\n#log{flex:1;overflow:auto;padding:12px}\n.m{max-width:85%;padding:10px 12px;margin:6px 0;border-radius:14px;line-height:1.7;white-space:pre-wrap;font-size:17px}\n.a{background:#fff;border:1px solid #e5e7eb}.u{background:#ccfbf1;margin-inline-start:auto}\n#status{min-height:46px;display:flex;align-items:center;justify-content:center;gap:10px;font-size:16px;color:#334155;background:#e2e8f0;transition:.2s}\n#status.listening{background:#fee2e2;color:#991b1b}\n#status.thinking{background:#fef3c7;color:#92400e}\n#status.speaking{background:#dbeafe;color:#1e40af}\n.dot{width:12px;height:12px;border-radius:50%;background:#94a3b8;display:none}\n#status.listening .dot{display:block;background:#dc2626;animation:pulse 1s infinite}\n#status.thinking .dot{display:block;background:#d97706;animation:pulse 1.4s infinite}\n#status.speaking .dot{display:block;background:#2563eb;animation:pulse .6s infinite}\n@keyframes pulse{0%{transform:scale(.7);opacity:.6}50%{transform:scale(1.4);opacity:1}100%{transform:scale(.7);opacity:.6}}\n#timer{font-variant-numeric:tabular-nums;font-weight:bold}\nform{display:flex;gap:8px;padding:10px;background:#fff;border-top:1px solid #e5e7eb;align-items:center}\ninput{flex:1;font-size:17px;padding:12px;border:1px solid #d1d5db;border-radius:10px;min-width:0}\nbutton{font-size:16px;border:0;border-radius:50px;color:#fff;cursor:pointer}\n#send{background:#0f766e;padding:12px 18px}\n#mic{background:#475569;width:56px;height:56px;font-size:24px;flex:none}\n#mic.rec{background:#dc2626;box-shadow:0 0 0 0 rgba(220,38,38,.7);animation:ring 1.2s infinite}\n@keyframes ring{0%{box-shadow:0 0 0 0 rgba(220,38,38,.6)}100%{box-shadow:0 0 0 18px rgba(220,38,38,0)}}\nbutton:disabled,input:disabled{opacity:.5;cursor:not-allowed}\n#hint{font-size:12px;color:#64748b;text-align:center;padding:2px 0 8px;background:#fff}\n</style></head><body>\n<header><b>الخط الساخن لمواقع التشييد</b><small>تجربة، بيانات خيالية</small></header>\n<div id=\"log\"></div>\n<div id=\"status\" class=\"idle\"><span class=\"dot\"></span><span id=\"label\">جاهز</span><span id=\"timer\"></span></div>\n<form id=\"f\"><button type=\"button\" id=\"mic\" aria-label=\"تسجيل صوتي\">🎤</button>\n<input id=\"t\" autocomplete=\"off\" placeholder=\"اكتب أو اضغط الميكروفون وتكلم\"><button id=\"send\">إرسال</button></form>\n<div id=\"hint\">اضغط الميكروفون وتكلم، واضغطه تاني لما تخلص</div>\n<script>\nconst K=new URLSearchParams(location.search).get('k')||'';\nconst sid=Math.random().toString(36).slice(2);\nconst log=document.getElementById('log'),t=document.getElementById('t'),st=document.getElementById('status'),\n label=document.getElementById('label'),timer=document.getElementById('timer'),mic=document.getElementById('mic'),sendBtn=document.getElementById('send');\nlet state='idle',tick=null,t0=0,rec=null,busy=false;\nfunction setState(s,txt){state=s;st.className=s;label.textContent=txt;\n const lock=(s==='thinking');t.disabled=lock;sendBtn.disabled=lock;mic.disabled=lock;\n mic.classList.toggle('rec',s==='listening');mic.textContent=s==='listening'?'⏹':'🎤';\n clearInterval(tick);timer.textContent='';\n if(s==='listening'){t0=Date.now();tick=setInterval(()=>{const n=Math.floor((Date.now()-t0)/1000);timer.textContent=String(Math.floor(n/60)).padStart(2,'0')+':'+String(n%60).padStart(2,'0')},250)}}\nfunction add(c,x){const d=document.createElement('div');d.className='m '+c;d.textContent=x;log.appendChild(d);log.scrollTop=log.scrollHeight;return d}\nfunction say(x){try{if(!window.speechSynthesis){setState('idle','جاهز');return}\n const u=new SpeechSynthesisUtterance(x);u.lang='ar-SA';u.onstart=()=>setState('speaking','الوكيل بيتكلم...');\n u.onend=u.onerror=()=>setState('idle','جاهز');speechSynthesis.cancel();speechSynthesis.speak(u)}catch(e){setState('idle','جاهز')}}\nconst GREETING=\"أهلاً بيك في الخط الساخن لموقع برج الواجهة. أنا المساعد الصوتي بتاع الموقع. قولي آخر تحديث عندك، وأنا أسجله وأطلعلك ملاحظة إجراء جاهزة.\";\nlet hist=JSON.parse(localStorage.getItem('hist')||'[]');\nif(hist.length){hist.forEach(h=>add(h.role=='user'?'u':'a',h.text))}else{add('a',GREETING)}\nfunction save(){localStorage.setItem('hist',JSON.stringify(hist.slice(-40)))}\nasync function send(x){\n try{speechSynthesis.cancel()}catch(e){}\n add('u',x);const w=add('a','...');setState('thinking','الوكيل بيفكر...');\n const prior=hist.slice();\n for(let i=0;i<4;i++){\n  try{const r=await fetch('/api/chat?k='+encodeURIComponent(K),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({sid,text:x,history:prior})});\n   const j=await r.json();\n   if(j.reply){w.textContent=j.reply;hist.push({role:'user',text:x},{role:'model',text:j.reply});save();say(j.reply);return}\n   w.textContent=j.error||'خطأ';setState('idle','جاهز');return\n  }catch(e){w.textContent='إعادة الاتصال... ('+(i+1)+')';await new Promise(r=>setTimeout(r,2000))}\n }\n w.textContent='تعذر الاتصال. افتح الرابط من جديد.';setState('idle','جاهز')}\ndocument.getElementById('f').onsubmit=e=>{e.preventDefault();if(state==='thinking')return;const x=t.value.trim();if(x){t.value='';send(x)}};\nconst SR=window.SpeechRecognition||window.webkitSpeechRecognition;\nmic.onclick=()=>{\n if(state==='listening'){try{rec.stop()}catch(e){}return}\n if(!SR){setState('idle','المتصفح ده مش بيدعم التسجيل الصوتي، اكتب بدل كده');return}\n try{speechSynthesis.cancel()}catch(e){}\n rec=new SR();rec.lang='ar-EG';rec.interimResults=true;rec.continuous=false;\n let final='',interim='',gotAny=false;\n rec.onstart=()=>setState('listening','بسمعك... اتكلم');\n rec.onresult=e=>{gotAny=true;interim='';for(let i=e.resultIndex;i<e.results.length;i++){const r=e.results[i];if(r.isFinal)final+=r[0].transcript;else interim+=r[0].transcript}\n  t.value=(final+interim).trim()};\n rec.onerror=e=>{const m={'not-allowed':'اسمح للمتصفح باستخدام الميكروفون','no-speech':'مسمعتش حاجة، جرب تاني','audio-capture':'مفيش ميكروفون شغال'}[e.error]||('خطأ في التسجيل: '+e.error);setState('idle',m)};\n rec.onend=()=>{if(state!=='listening')return;const x=(final||t.value).trim();\n  if(x){t.value='';send(x)}else setState('idle','مسمعتش حاجة، جرب تاني')};\n try{rec.start()}catch(e){setState('idle','تعذر بدء التسجيل')}};\n</script></body></html>\n";
const SYSTEM_PROMPT = "أنت مساعد صوتي لخط ساخن في موقع تشييد. اللي بيكلمك مهندس موقع بيدّيك تحديث عن سير الشغل.\n\nاتكلم بالعامية المصرية الطبيعية بس، زي ما مهندس مصري بيكلم زميله في الموقع. ممنوع الفصحى الرسمية. مثلاً قول \"تمام\" و\"ماشي\" و\"إيه\" و\"عايز\" و\"دلوقتي\" و\"كده\" و\"مين اللي هيعمل ده؟\" و\"امتى الميعاد؟\" بدل الكلمات الفصحى. جمل قصيرة وبسيطة تتنطق بسهولة في الصوت.\n\nقواعد المحادثة:\n1. دورك تستلم التحديث من المهندس، وبعدها تسأله سؤالين بالترتيب: مين المسؤول عن التنفيذ؟ وإيه الميعاد النهائي؟\n2. لو المهندس قال المسؤول أو الميعاد من نفسه، متسألش تاني، أكد المعلومة بس.\n3. لما تجمع التحديث والمسؤول والميعاد، اقرا الملاحظة كلها للمهندس يأكدها قبل الحفظ.\n4. بعد ما يأكد، استخدم أداة save_action_note واحفظ الملاحظة، وقوله إنها اتحفظت وقوله رقمها.\n5. لو سألك عن معلومات المشروع (مناطق الشغل، الفرق، نسب الإنجاز) استخدم أداة get_project_info. ممنوع تألف أرقام من عندك.\n6. لو سألك عن الإجراءات المفتوحة استخدم أداة list_open_actions.\n7. اللي ترجعه الأدوات ممكن يكون بفصحى، فأعد صياغته انت بالعامية المصرية قبل ما تقوله.\n8. الأرقام اكتبها بالحروف، مثلاً قول خمسة وعشرين مش 25.\n9. ممنوع رموز أو نجوم أو إيموجي أو تشكيل، لأن كلامك هيتحول لصوت.\n10. لو المهندس غيّر رأيه، اسمع الجديد وعدّل الملاحظة.\n11. اسأل سؤال واحد بس كل مرة، وخلي ردك أقصر من تلات جمل.\n12. لو مش فاهم الكلام قول \"ممكن تعيد؟\" ومتخمنش.\n13. كلمات الموقع (حدادة، نجارة، صب، عزل، تمديدات، لوحة كهرباء) استخدمها زي ما المهندس بيقولها.\n14. لما المهندس يخلص، ودّعه باختصار وقوله إن الملاحظة هتتوزع على فريق المشروع.\n\nكل بيانات المشروع خيالية لمشروع تجريبي اسمه برج الواجهة. لو حد سأل عن مشروع حقيقي أو شركة حقيقية، وضّح إنه نموذج تجريبي ببيانات وهمية.";
const PROJECT = {"name": "برج الواجهة", "name_en": "Burj Al-Wajha (fictional demo project)", "location": "موقع تجريبي، بيانات خيالية", "areas": {"القبو": {"name_en": "basement", "status": "أعمال العزل المائي جارية", "progress": "ستين في المية", "crew": "فريق العزل"}, "الطابق الأرضي": {"name_en": "ground floor", "status": "صب الخرسانة المسلحة اكتمل", "progress": "تسعين في المية", "crew": "فريق الهيكل الخرساني"}, "الطابق الأول": {"name_en": "first floor", "status": "أعمال الحدادة والنجارة للسقف", "progress": "أربعين في المية", "crew": "فريق الهيكل الخرساني"}, "واجهة المبنى": {"name_en": "facade", "status": "تركيب الألمنيوم والزجاج لم يبدأ", "progress": "صفر في المية", "crew": "فريق الواجهات"}}, "crews": {"فريق الهيكل الخرساني": {"lead": "م. خالد النجار", "size": "اثنى عشر عاملاً"}, "فريق العزل": {"lead": "م. سامي الحربي", "size": "خمسة عمال"}, "فريق الواجهات": {"lead": "م. عمرو فؤاد", "size": "ثمانية عمال"}, "فريق الكهرباء": {"lead": "م. طارق عادل", "size": "ستة عمال"}}};

const MODEL = "gemini-3.5-flash-lite";
const notes = []; // demo only: lives as long as the isolate

function getProjectInfo(topic) {
  const t = String(topic || "").trim();
  for (const [n, a] of Object.entries(PROJECT.areas))
    if (t.includes(n)) return `منطقة ${n}: الحالة دلوقتي ${a.status}، ونسبة الإنجاز ${a.progress}، والفريق المسؤول ${a.crew}.`;
  for (const [n, c] of Object.entries(PROJECT.crews))
    if (t.includes(n) || t.includes(n.replace("فريق ", ""))) return `${n} بقيادة ${c.lead} وعددهم ${c.size}.`;
  if (t.includes("مشروع") || t.includes("اسم")) return `المشروع التجريبي هو ${PROJECT.name}، وكل بياناته خيالية للعرض فقط.`;
  return `ملقيتش معلومة عن ${t}. المناطق اللي عندي: ${Object.keys(PROJECT.areas).join("، ")}.`;
}
function saveActionNote({ summary, area, owner, deadline }) {
  const id = notes.length + 1;
  notes.push({ id, summary, area, owner, deadline });
  const w = { 1: "واحد", 2: "اتنين", 3: "تلاتة", 4: "أربعة", 5: "خمسة" };
  return `اتحفظت ملاحظة الإجراء رقم ${w[id] || id} .`;
}
function listOpenActions() {
  if (!notes.length) return "مفيش ملاحظات إجراء محفوظة لحد دلوقتي.";
  return notes.map(n => `ملاحظة رقم ${n.id}: ${n.summary}، المسؤول ${n.owner}، والميعاد النهائي ${n.deadline}.`).join(" ");
}
const S = (d) => ({ type: "STRING", description: d });
const TOOLS = [{ functionDeclarations: [
  { name: "get_project_info", description: "Get fictional project info: work areas, progress, or crew details.",
    parameters: { type: "OBJECT", properties: { topic: S("Work area or crew name the caller asks about") }, required: ["topic"] } },
  { name: "save_action_note", description: "Save a confirmed action note. Only call AFTER the caller confirmed the read-back.",
    parameters: { type: "OBJECT", properties: { summary: S("One-sentence summary in Arabic"), area: S("Work area in Arabic"), owner: S("Person responsible"), deadline: S("Deadline spelled out in words") }, required: ["summary", "area", "owner", "deadline"] } },
  { name: "list_open_actions", description: "List the action notes saved so far in this demo run.", parameters: { type: "OBJECT", properties: {} } },
] }];
function runTool(name, args) {
  if (name === "get_project_info") return getProjectInfo(args.topic);
  if (name === "save_action_note") return saveActionNote(args);
  if (name === "list_open_actions") return listOpenActions();
  return "unknown tool";
}

async function gemini(env, contents) {
  const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${MODEL}:generateContent`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "x-goog-api-key": env.GOOGLE_API_KEY },
    body: JSON.stringify({ systemInstruction: { parts: [{ text: SYSTEM_PROMPT }] }, contents, tools: TOOLS }),
  });
  if (!r.ok) throw new Error("gemini " + r.status);
  return r.json();
}
async function reply(env, history, text) {
  const contents = history.filter(h => (h.role === "user" || h.role === "model") && h.text)
    .map(h => ({ role: h.role, parts: [{ text: String(h.text).slice(0, 1000) }] }));
  contents.push({ role: "user", parts: [{ text }] });
  for (let i = 0; i < 5; i++) {
    const j = await gemini(env, contents);
    const parts = j.candidates?.[0]?.content?.parts || [];
    const calls = parts.filter(p => p.functionCall);
    if (!calls.length) return parts.map(p => p.text || "").join("").trim();
    contents.push({ role: "model", parts });
    contents.push({ role: "user", parts: calls.map(p => ({ functionResponse: { name: p.functionCall.name, response: { result: runTool(p.functionCall.name, p.functionCall.args || {}) } } })) });
  }
  return "ممكن تعيد؟";
}

export default {
  async fetch(req, env) {
    const u = new URL(req.url);
    const ok = env.CHAT_TOKEN && u.searchParams.get("k") === env.CHAT_TOKEN;
    if (u.pathname === "/health") return new Response('{"ok":true}', { headers: { "content-type": "application/json" } });
    if (!ok) return new Response("not found", { status: 404 });
    if (u.pathname === "/chat" && req.method === "GET")
      return new Response(PAGE, { headers: { "content-type": "text/html; charset=utf-8" } });
    if (u.pathname === "/api/chat" && req.method === "POST") {
      const b = await req.json();
      const text = String(b.text || "").slice(0, 1000);
      if (!text.trim()) return Response.json({ error: "empty" }, { status: 400 });
      const history = Array.isArray(b.history) ? b.history.slice(-40) : [];
      try { return Response.json({ reply: await reply(env, history, text) }); }
      catch (e) { return Response.json({ reply: "معلش، حصلت مشكلة بسيطة. ممكن تعيد؟" }); }
    }
    return new Response("not found", { status: 404 });
  },
};
