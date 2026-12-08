# Build Plan - Twilio Voice AI Hackathon (Track 1)

Prepared Dec 8, 2026. Sources: https://twilio.devpost.com/resources, https://twilio.devpost.com/rules, Twilio Conversation Relay docs.

## Concept

خط ساخن عربي لمواقع التشييد: a site engineer calls, speaks a status update in Arabic, the agent asks for the action owner and deadline, reads the note back, and saves a structured action note. Fictional demo data only (demo project: برج الواجهة).

## Architecture

```
Caller (Arabic) -> Twilio number -> Conversation Relay (STT + TTS + barge-in)
   -> WebSocket -> FastAPI app (main.py) -> Gemini 2.5 Flash
      -> tools.py: get_project_info / save_action_note / list_open_actions
         -> site_data.py (fictional data) + action_notes.jsonl
```

- **Conversation Relay** over Agent Connect / Media Streams / SIP: the hackathon's recommended fast path. Twilio handles speech recognition, TTS, and interruptions; our app only exchanges text with the LLM. Full control over prompts and tools, which is where the demo's value lives.
- **Arabic**: Conversation Relay supports `ar-SA`; Google TTS has Arabic Chirp3 HD voices (`ar-XA`, e.g. `ar-XA-Chirp3-HD-Charon`). Verified on Twilio's TTS and Conversation Relay docs.
- **Gemini** starter kit (Python): https://github.com/rishabkumar7/twilio-cr-gemini-python, linked from the official resources page. Chosen over the OpenAI/Anthropic Node.js kits because Google AI Studio gives a free API key (no card), Gemini handles Arabic well, and Python keeps the code short for a first build. Third-party model costs are NOT covered by the Twilio credit, so a free-tier LLM matters.

## Milestones

1. **Done (this phase, no credit needed):** build plan, starter code adapted for the Arabic hotline, fictional data, README, .gitignore. Text-mode testing of the agent logic is possible locally without Twilio (call the Gemini session directly) if we want an early sanity check.
2. **When the $25 credit lands:** redeem promo code (Billing -> Add more funds -> Redeem promo code), which upgrades the account off the Limited trial and unlocks Conversation Relay. Buy a voice-capable number, run ngrok, set the number webhook to /twiml, make the first live Arabic call.
3. **Iterate:** tune the Arabic prompt and voice with short test calls; add the owner/deadline/read-back polish; keep calls short to stretch the credit.
4. **Demo video:** record a sub-3-minute public YouTube demo of a real call plus the saved action note.
5. **Submission:** public GitHub repo + Devpost submission before Jan 25, 2027 5:00 pm PT (Jan 26, 04:00 AST). Project must stay live and testable until judging ends Feb 16.

## What the credit unblocks

- Conversation Relay itself (not on trial accounts) and buying a phone number.
- Live end-to-end calls. Everything else (code, prompt, tools, repo prep, video script) can proceed now.

## Cost guardrails (from the resources page)

- Develop locally with ngrok; pay only for voice minutes while on a call.
- Keep test calls short; iterate on the prompt in text first.
- Watch Billing > Overview; set usage triggers. Promo code expires Jan 25, 2027 5:00 pm PT.
- Never commit API keys; .env is gitignored.

## GitHub repo plan

No GitHub account found for Ahmed: the vault holds only his Google login, memory has no GitHub record, and the GitHub integration is not connected. Two paths, pending his answer:

- If he already has a GitHub account: connect it to Instinct (OAuth link) and the repo can be created and pushed through the integration. Suggested repo name: `construction-hotline-ar` (public, MIT license).
- If he does not: creating a GitHub account for him needs his explicit confirmation first. Stopped here per instructions; nothing created.

Until the repo exists, the codebase lives in the workspace folder `construction-hotline/`.
