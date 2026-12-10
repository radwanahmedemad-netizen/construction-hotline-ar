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


def test_signature_check(monkeypatch):
    from main import twilio_signature

    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "secret")
    assert client.post("/twiml").status_code == 403
    sig = twilio_signature("secret", "https://demo.ngrok-free.app/twiml", {})
    assert client.post("/twiml", headers={"X-Twilio-Signature": sig}).status_code == 200
    # matches Twilio's official RequestValidator (checked when building this test)
    assert twilio_signature("tok", "https://x.ngrok-free.app/twiml", {"CallSid": "CA1", "From": "+1415"}) == \
        "Cdqc1tJjh949ePjL9Qp2/lhzAes="


def test_ws_token(monkeypatch):
    import pytest
    from starlette.websockets import WebSocketDisconnect

    monkeypatch.setenv("WS_TOKEN", "tok")
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws?t=bad") as ws:
            ws.receive_text()
    with client.websocket_connect("/ws?t=tok") as ws:
        ws.send_text(json.dumps({"type": "setup", "callSid": "CA2"}))


def test_webchat(monkeypatch, tmp_path):
    monkeypatch.setenv("CHAT_TOKEN", "k1")
    monkeypatch.setattr(tools, "NOTES_FILE", str(tmp_path / "n.jsonl"))
    assert client.get("/chat").status_code == 404
    assert client.get("/chat?k=k1").status_code == 200
    assert client.post("/api/chat?k=bad", json={"sid": "s", "text": "x"}).status_code == 403
    r = client.post("/api/chat?k=k1", json={"sid": "s", "text": "تحديث"})
    assert r.status_code == 200 and r.json()["reply"]
