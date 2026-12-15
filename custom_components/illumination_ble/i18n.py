"""Shared UI text, with English fallback and regional-language normalization."""
import json
from pathlib import Path

LOCALIZATIONS = json.loads((Path(__file__).parent / "locales.json").read_text())

def strings(language=None):
    language = (language or "en").lower().replace("_", "-").split("-")[0]
    return LOCALIZATIONS.get(language, LOCALIZATIONS["en"])
