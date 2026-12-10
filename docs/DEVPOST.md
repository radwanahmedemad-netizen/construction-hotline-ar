# Devpost submission draft

**Name:** Construction Hotline AR (الخط الساخن لمواقع التشييد)

**Tagline:** Call, speak Arabic, get a structured site action note.

**Inspiration:** Site engineers get updates verbally and lose time turning them into action items with an owner and a deadline.

**What it does:** A caller phones a Twilio number and gives a spoken status update in Arabic. The agent asks who owns the action and the deadline (skipping what was already said), reads the note back, and after confirmation saves it. It can also answer fictional project questions and list open actions. All data is fictional.

**How we built it:** Twilio Conversation Relay (ar-SA, Google Chirp3 HD voice, Deepgram STT) over a WebSocket to a FastAPI server; Gemini 2.5 Flash with tool calling (get_project_info, save_action_note, list_open_actions). The LLM call runs off the event loop and failures fall back to a spoken retry line.

**Challenges:** Spoken Arabic needs numbers as words, short sentences and no symbols; handling barge-in; keeping the confirm-before-save rule reliable.

**What's next:** Real project integrations, English/Arabic switching, WhatsApp delivery of notes.

**Built with:** Twilio Conversation Relay, Python, FastAPI, Google Gemini.
**Track:** 1, The Voice AI Agent. **Repo:** https://github.com/radwanahmedemad-netizen/construction-hotline-ar
