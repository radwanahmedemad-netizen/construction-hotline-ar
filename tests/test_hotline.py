import json
import os
import xml.dom.minidom

os.environ["OFFLINE"] = "1"
os.environ["NGROK_URL"] = "demo.ngrok-free.app"

from fastapi.testclient import TestClient

import tools
from main import app

client = TestClient(app)


def test_twiml_is_valid_xml_with_arabic_and_ws_url():
    r = client.post("/twiml")
    assert r.status_code == 200
    doc = xml.dom.minidom.parseString(r.text)
    cr = doc.getElementsByTagName("ConversationRelay")[0]
    assert cr.getAttribute("url") == "wss://demo.ngrok-free.app/ws"
    assert cr.getAttribute("language") == "ar-SA"
    assert "برج الواجهة" in cr.getAttribute("welcomeGreeting")


def test_full_call_saves_action_note(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "NOTES_FILE", str(tmp_path / "notes.jsonl"))
    with client.websocket_connect("/ws") as ws:
        ws.send_text(json.dumps({"type": "setup", "callSid": "CA1"}))
        replies = []
        for said in ["الطابق الأول فيه تأخير في الحدادة", "م. خالد", "الخميس", "أيوه احفظها"]:
            ws.send_text(json.dumps({"type": "prompt", "voicePrompt": said}))
            replies.append(json.loads(ws.receive_text()))
    assert all(r["type"] == "text" and r["last"] for r in replies)
    assert "تم حفظ" in replies[-1]["token"]
    saved = json.loads((tmp_path / "notes.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert saved["owner"] == "م. خالد" and saved["deadline"] == "الخميس"


def test_tools():
    assert "الطابق الأول" in tools.get_project_info("الطابق الأول")
    assert "لم أجد" in tools.get_project_info("شيء غير موجود")
