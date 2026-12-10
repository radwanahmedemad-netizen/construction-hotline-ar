"""Text-mode simulator: talk to the hotline agent in the terminal, no Twilio needed.

  python simulate.py            # real Gemini if GOOGLE_API_KEY is set
  python simulate.py --offline  # scripted offline backend
"""
import sys

from dotenv import load_dotenv

load_dotenv()
if "--offline" in sys.argv:
    import os
    os.environ["OFFLINE"] = "1"

from llm import get_backend
from prompts import WELCOME_GREETING

chat = get_backend().new_chat()
print("Agent:", WELCOME_GREETING)
while True:
    try:
        said = input("You: ").strip()
    except EOFError:
        break
    if not said:
        break
    print("Agent:", chat.send(said))
