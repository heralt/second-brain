from pathlib import Path
from read_write_notes import find_note_paths, read_note, get_or_create_note_id
import json

def extract_title(content, fallback):
    # Gebruik de eerste Markdown-hoofdkop als titel
    for line in content.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            if title:
                return title

    #gebruik bestand naam als er geen titel is
    return fallback

def build_index(vault_path, cards_path):
    # Zoek kaarten in de opgegeven zettelkasten-map
    paths = find_note_paths(cards_path)
    cards = []
    seen_ids = set()

    for path in paths:
        # Lees de eigenschappen en tekst met onze bestaande functie.
        metadata, content = read_note(path)

        # Lees de bestaande ID of maak en bewaar een nieuwe.
        note_id = get_or_create_note_id(path, metadata, content)

        # Stop als twee kaarten dezelfde ID hebben.
        if note_id in seen_ids:
            raise ValueError(f"Dubbele kaart-ID gevonden in: {path}")

        seen_ids.add(note_id)

        # Gebruik de bestandsnaam zonder extensie als er geen titel is.
        title = extract_title(content, path.stem)

        #Verzamel de gegevens van deze kaart.
        cards.append({
            "id": note_id,
            "path": path.relative_to(vault_path).as_posix(),
            "title": title,
            "content": content,
        })

    return cards

def save_index(cards, index_path):
    # Selecteer alleen de vier velden voor het JSON-bestand
    index = []

    for card in cards:
        index.append({
            "id": card["id"],
            "path": card["path"],
            "title": card["title"],
            "embedding": None,  # Dit script vult nog geen zoekvector in.
        })

    # Schrijf de index als JSON naar het opgegeven pad.
    write_json(index_path, index)



#TODO: We doen dit elke opnieuw en herschrijft de waardes steeds opnieuw. Dus dubbel op. Fix dat.
def write_json(path, data):
    # zet Python-gegevens om naar leesbare JSON
    text = json.dumps(data, ensure_ascii=False, indent=2)

    # Bewaar de JSON op het opgegeven pad.
    Path(path).write_text(text + "\n", encoding="utf-8")