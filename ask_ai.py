import os
from pathlib import Path
from typing import Literal
from openai import OpenAI
from pydantic import BaseModel

KEY_FILE = Path(__file__).resolve().with_name(".openai_api_key")


def create_openai_client() -> OpenAI:
    try:
        api_key = KEY_FILE.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        api_key = ""

    # Gebruik de bestaande omgevingsvariabele als het bestand leeg is of ontbreekt.
    api_key = api_key or os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ValueError(f"Vul je OpenAI API-key in op de eerste regel van {KEY_FILE}.")
    return OpenAI(api_key=api_key)


# Dit schema bepaalt welke velden de AI bij een ruwe gedachte moet teruggeven.
class ProcessedThought(BaseModel):
    title: str
    summary: str
    uncertainties: list[str]
    note_type: Literal["onderwerp", "inzicht", "vraag", "idee"]
    clarity: Literal["clear","unclear"]


def process_thought(status: str, text: str, prompt_path: Path) -> ProcessedThought | str:
    if not text.strip():
        raise ValueError("De gedachte is leeg.")

    # Zoek het promptbestand vanaf de map van dit Python-bestand.
    prompt = (Path(__file__).parent / prompt_path).read_text(encoding="utf-8")
    client = create_openai_client()
    request = {
        "model": "gpt-6-luna",
        "input": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": text},
        ],
        "store": False,
    }

    if status == "unprocessed":
        # Zet het antwoord om in een ProcessedThought met vaste velden.
        response = client.responses.parse(**request, text_format=ProcessedThought)
        if response.output_parsed is None:
            raise RuntimeError("Geen bruikbaar AI-resultaat ontvangen.")
        return response.output_parsed

    if status == "processed":
        # Geef de herschreven tekst rechtstreeks terug.
        response = client.responses.create(**request)
        return response.output_text

    raise ValueError(f"Onbekende status: {status}")
