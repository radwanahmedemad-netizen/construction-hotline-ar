# Web chat as a Cloudflare Worker (optional test page)

Same Arabic prompt and tools as the phone hotline, served from a Worker so you can try the
brain without a phone call. Not the Twilio call path (that is `main.py`).

    cd worker
    npx wrangler secret put GOOGLE_API_KEY   # Gemini key from AI Studio
    npx wrangler secret put CHAT_TOKEN       # any long random string
    npx wrangler deploy
    # open https://<worker>.<your-subdomain>.workers.dev/chat?k=<CHAT_TOKEN>

Demo data is fictional. Saved notes live in memory for the life of the isolate.
