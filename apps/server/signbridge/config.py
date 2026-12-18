"""All tunables in one place. Override any of them in apps/server/.env."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[3]  # repo root

XAI_API_KEY = os.getenv("XAI_API_KEY", "")
# docs.x.ai now redirects to docs.grok.com; both api.x.ai and api.grok.com serve the API.
XAI_BASE_URL = os.getenv("XAI_BASE_URL", "https://api.x.ai/v1")

# Models (see https://docs.grok.com/docs/models). Fast non-reasoning for live translation,
# flagship for the vision fallback where accuracy matters more than latency.
GROK_TEXT_MODEL = os.getenv("GROK_TEXT_MODEL", "grok-4.20-0309-non-reasoning")
GROK_VISION_MODEL = os.getenv("GROK_VISION_MODEL", "grok-4.7")
GROK_TTS_VOICE = os.getenv("GROK_TTS_VOICE", "eve")

# Claude stands in for Grok's text and vision when no xAI key is set (not for TTS/STT).
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")
CLAUDE_EFFORT = os.getenv("CLAUDE_EFFORT", "low")  # low | medium | high: short, latency-bound calls



def llm_provider() -> str:
    """Which model translates: "grok" when its key is set, else "claude", else "" (rule-based)."""
    return "grok" if XAI_API_KEY else ("claude" if ANTHROPIC_API_KEY else "")

# Which sign language we translate. Templates live in data/signs/<SIGN_LANGUAGE>/<GLOSS>/*.json
SIGN_LANGUAGE = os.getenv("SIGN_LANGUAGE", "ASL")  # or "OGS" (Austrian Sign Language)
SPOKEN_LANGUAGE = os.getenv("SPOKEN_LANGUAGE", "en")  # "de" for ÖGS <-> German
TEMPLATE_DIR = Path(os.getenv("TEMPLATE_DIR", ROOT / "data" / "signs" / SIGN_LANGUAGE))
SIGN_CLIP_DIR = Path(os.getenv("SIGN_CLIP_DIR", ROOT / "apps" / "web" / "public" / "signs"))

# DTW distance above which the template recogniser gives up and asks Grok vision.
# 2.825 is just above the farthest correct webcam take (a TWO example at 2.825).
# Leave-one-out on the café templates, including the recorded TWO and HOW-MUCH
# takes, still names the right gloss every time, so this accepts those five
# takes that 0.873 rejected and adds no false accepts.
REJECT_DISTANCE = float(os.getenv("REJECT_DISTANCE", "2.825"))

MAZED_API_KEY = os.getenv("MAZED_API_KEY", "")
