from read_write_notes import preprocess_inbox_notes, create_zettels_from_inbox
from pathlib import Path
from search import build_index, save_index

#Ik kan hier nog relative paden gebruiken
vault_path = Path("/Users/heralt/Library/Mobile Documents/iCloud~md~obsidian/Documents/heralt_fault")

inbox_path = vault_path / "00 - inbox"
cards_path = vault_path / "3 - Zettelkasten"


def main():
    # Verwerk eerst de ruwe inboxnotities. Gebruik daarna de verwerkte notities voor kaarten.
    preprocess_inbox_notes(inbox_path)
    create_zettels_from_inbox(inbox_path)

if __name__ == "__main__":
    main()



# # Deze regels bouwen de zoekindex ook op als een ander bestand main.py importeert.
# cards = build_index(vault_path,cards_path)

# # Bewaar de JSON-index naast dit Python-bestand.
# index_path = Path(__file__).with_name("search_index.json")

# save_index(cards, index_path)

