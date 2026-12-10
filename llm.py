"""LLM backends for the hotline.

The hotline talks to a small `Chat` interface: `chat.send(text) -> str`.
- GeminiBackend: the real model (needs GOOGLE_API_KEY, free tier from AI Studio).
- ScriptedBackend: a deterministic offline stand-in used by tests and the
  text-mode simulator (`python simulate.py --offline`), so the call flow can be
  verified without any API key or paid Twilio calls.
"""

import os

import tools
from prompts import SYSTEM_PROMPT

TOOL_FUNCS = [tools.get_project_info, tools.save_action_note, tools.list_open_actions]
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


class GeminiBackend:
    def __init__(self, api_key: str):
        from google import genai

        self._genai = genai
        self._client = genai.Client(api_key=api_key)

    def new_chat(self, history=None):
        """history: optional [{"role": "user"|"model", "text": str}] to resume a conversation."""
        from google.genai import types

        past = [
            types.Content(role=h["role"], parts=[types.Part(text=h["text"])])
            for h in (history or [])
            if h.get("role") in ("user", "model") and h.get("text")
        ]
        session = self._client.chats.create(
            model=MODEL,
            history=past,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT, tools=TOOL_FUNCS
            ),
        )
        return _GeminiChat(session, self)


class _GeminiChat:
    def __init__(self, session, owner):
        self._session = session
        self._owner = owner  # keep the client alive; it closes when garbage collected

    def send(self, text: str) -> str:
        return (self._session.send_message(text).text or "").strip()


class ScriptedBackend:
    """Walks the intended flow: update -> owner -> deadline -> read-back -> save."""

    def new_chat(self, history=None):
        return _ScriptedChat()


class _ScriptedChat:
    def __init__(self):
        self.step = 0
        self.update = ""
        self.owner = ""
        self.deadline = ""

    def send(self, text: str) -> str:
        self.step += 1
        if self.step == 1:
            self.update = text
            return "تمام، سجلت التحديث. مين المسؤول عن تنفيذ الإجراء؟"
        if self.step == 2:
            self.owner = text
            return "والموعد النهائي إيه؟"
        if self.step == 3:
            self.deadline = text
            return (
                f"أقرأ لك الملاحظة: {self.update}. المسؤول {self.owner}. "
                f"الموعد {self.deadline}. هل أحفظها؟"
            )
        if self.step == 4:
            return tools.save_action_note(
                self.update, "غير محدد", self.owner, self.deadline
            ) + " الملاحظة هتتوزع على فريق المشروع."
        return "تم. مع السلامة."


def get_backend():
    key = os.getenv("GOOGLE_API_KEY")
    if not key or os.getenv("OFFLINE") == "1":
        print("No GOOGLE_API_KEY (or OFFLINE=1): using the scripted offline backend.")
        return ScriptedBackend()
    return GeminiBackend(key)
