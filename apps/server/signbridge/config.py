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

# Which sign language we translate. Templates live in data/signs/<SIGN_LANGUAGE>/<GLOSS>/*.json
SIGN_LANGUAGE = os.getenv("SIGN_LANGUAGE", "ASL")  # or "OGS" (Austrian Sign Language)
SPOKEN_LANGUAGE = os.getenv("SPOKEN_LANGUAGE", "en")  # "de" for ÖGS <-> German
TEMPLATE_DIR = Path(os.getenv("TEMPLATE_DIR", ROOT / "data" / "signs" / SIGN_LANGUAGE))
SIGN_CLIP_DIR = Path(os.getenv("SIGN_CLIP_DIR", ROOT / "apps" / "web" / "public" / "signs"))

# DTW distance above which the template recogniser gives up and asks Grok vision.
# 0.873 sits between same-gloss and other-gloss distances on the café templates
# (see signbridge.recognizer.eval). Same-gloss pairs there are a time subsample
# of one public clip, so a second signer may need this raised.
REJECT_DISTANCE = float(os.getenv("REJECT_DISTANCE", "0.873"))

MAZED_API_KEY = os.getenv("MAZED_API_KEY", "")
