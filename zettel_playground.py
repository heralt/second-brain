from read_write_notes import find_note_paths, read_note
from pathlib import Path 
from ask_ai import create_openai_client
from pydantic import BaseModel

def load_processed_cards(inbox_path):
    # Neem alleen inboxnotities mee waarvan de eerste verwerking klaar is.
    cards = []

    for path in find_note_paths(inbox_path):
        metadata, content = read_note(path)

        if metadata.get("status") != "processed":
            continue

        #TODO: Er kunnen later ook processed maar unclear kaarten in de inbox zijn
        # if metadata.get("clarity") != "clear": 
        #     continue

        cards.append({
            "path": path,
            "metadata": metadata,
            "content": content,
        })

    return cards

class CoreThought(BaseModel):
    title: str
    summary: str

# De AI geeft een lijst terug met een titel en samenvatting per gedachte.
class CoreThoughts(BaseModel):
    thoughts: list[CoreThought]

def extract_core_thoughts(text: str) -> CoreThoughts:
    if not text.strip():
        raise ValueError("De tekst is leeg.")

    prompt = (
        Path(__file__).parent
        /"prompts"
        /"extract_core_thoughts.txt"
    ).read_text(encoding="utf-8")

    client = create_openai_client()

    response = client.responses.parse(
        model="gpt-6-luna",
        input=[
            {"role":"system","content": prompt},
            {"role": "user", "content": text}
        ],
        text_format=CoreThoughts,
        store=False,
    )

    if response.output_parsed is None:
        raise RuntimeError("Geen bruikbaar AI-resultaat ontvangen.")

    return response.output_parsed

# Lees de tekst tussen '## Kern' en de eerstvolgende kop van hetzelfde niveau.
def extract_core(content):
    _, found, rest = content.partition("## Kern")

    if not found:
        raise ValueError("Sectie 'Kern' ontbreekt.")

    return rest.split("\n## ", 1)[0].strip()

def main():
    vault_path = Path(
        "/Users/heralt/Library/Mobile Documents/"
        "iCloud~md~obsidian/Documents/heralt_fault"
    )
    inbox_path = vault_path / "00 - inbox"

    print(f"\n{' ZETTEL PLAYGROUND ':=^60}\n")

    cards = load_processed_cards(inbox_path)

    if not cards:
            print("Geen verwerkte kaarten gevonden.")
            return

    for card in cards:
        print(card["content"])
        print("\n")

    # Probeer de splitsing op één kaart door de regels hieronder te activeren.
    # card = cards[1]
    # print(card)
    # core = extract_core(card["content"])
    # result = extract_core_thoughts(core)
    # print(result.thoughts[0].title)

if __name__ == "__main__":
    main()
