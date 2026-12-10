# Demo video script (target 2:30, limit 3:00)

Language: Arabic on the call, English captions/voiceover for judges.

| Time | Screen | Voiceover / audio |
|---|---|---|
| 0:00-0:15 | Photo/clip of a site, title card "Construction Hotline AR" | "Site engineers lose hours writing up verbal updates. This is a hotline you call, speak Arabic, and get a structured action note." |
| 0:15-0:35 | Architecture diagram (README) | "Twilio Conversation Relay handles Arabic speech-to-text, text-to-speech and interruptions. A FastAPI WebSocket server exchanges text with Gemini, which calls three tools." |
| 0:35-1:50 | Phone screen showing the call + terminal logs side by side | LIVE CALL (Arabic): engineer reports a delay on the first floor formwork; agent asks who owns it and the deadline; engineer answers; agent reads the note back; engineer confirms; agent saves it. Include one interruption (barge-in). |
| 1:50-2:15 | `action_notes.jsonl` open | Show the saved structured note: summary, area, owner, deadline, timestamp. |
| 2:15-2:30 | Repo page + tests | "Open source, runs offline with a simulator and tests. All project data is fictional." |

Recording notes: record the call from the phone screen plus a screen capture of terminal logs; upload to YouTube as Public; keep under 3:00.
