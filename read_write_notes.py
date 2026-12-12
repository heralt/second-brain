from pathlib import Path 
from ask_ai import process_thought
import frontmatter
import json
from uuid import uuid4
from embeddings import embed_kaart, save_embeddings
from numpy import ndarray

from shutil import move

def read_note(path):
    text = Path(path).read_text(encoding='utf-8')
    # Haal de YAML-metadata en de Markdown-tekst uit elkaar.
    note = frontmatter.loads(text)

    return note.metadata, note.content

def preprocess_inbox_notes(inbox_path: Path, ) -> None:
    """zoekt naar notes met status: unprocessed en maakt er processed van"""
    while True:
        # Zoek na elke verwerking opnieuw naar de eerstvolgende ruwe notitie.
        note_path = find_next_unprocessed_note(inbox_path)

        if note_path is None:
            print("Je Inbox is helemaal verwerkt.")
            break

        preprocess_prompt_path = "prompts/prompt.txt"
        print(f"Verwerken: {note_path.name}")  # .name geeft de bestandsnaam zonder de map.

        metadata, thought = read_note(note_path)

        result = process_thought(metadata["status"], thought, preprocess_prompt_path)

        save_processed_note(note_path, metadata, thought, result)

def save_processed_note(path, metadata, original, result):

    # Bewaar de uitkomst van de AI in een kopie van de metadata.
    updated_metadata = metadata.copy()
    updated_metadata["status"] = (
        "needs_clarification"
        if result.clarity == "unclear"
        else "processed"
    )
    updated_metadata["note_type"] = result.note_type
    updated_metadata["clarity"] = result.clarity

    sections = [
        f"# {result.title}",
        f"## Kern\n\n{result.summary}",
    ]

    if result.uncertainties:
        uncertainties = "\n".join(
            f"- {item}" for item in result.uncertainties
        )
        sections.append(f"## Onduidelijkheden\n\n{uncertainties}")

    sections.append(f"## Originele gedachte\n\n{original}")

    note = frontmatter.Post(
        "\n\n".join(sections),
        **updated_metadata,
    )

    # Schrijf de verwerkte inhoud terug naar de oorspronkelijke inboxnotitie.
    Path(path).write_text(
        frontmatter.dumps(note) + "\n",
        encoding="utf-8",
    )

# Geef het pad van de eerste ruwe notitie terug, of None als er geen is.
def find_next_unprocessed_note(inbox_path):
    inbox = Path(inbox_path)

    if not inbox.is_dir():
        raise ValueError(f"Inbox-map niet gevondenL {inbox}")

    #Bekijk alleen Markdown-bestanden direct in deze map.
    for path in sorted(inbox.glob("*.md")):
        metadata, _ = read_note(path)

        if metadata.get("status") == "unprocessed":
            return path

    return None

def find_note_paths(vault_path):
    # Maak van het opgegeven pad een mapobject
    vault = Path(vault_path)

    if not vault.is_dir():
        raise ValueError(f"Vault niet gevonden: {vault}")

    #verzamel de gevonden kaartpaden
    paths = []

    # Zoek Markdown-bestanden in de vault en alle submappen
    for path in sorted(vault.rglob("*.md")):
        # Bekijk alleen mapnamen binnen deze vault.
        folders = path.relative_to(vault).parts[:-1]

        # Sla verborgen mappen over
        if any(folder.startswith(".") for folder in folders):
            continue

        if path.is_file():
            paths.append(path)

    return paths

def get_or_create_note_id(path,metadata,content):
    # Gebruik de bestaande ID als die er is
    note_id = metadata.get("id")

    if note_id is not None:
        if not isinstance(note_id, str) or not note_id.strip():
            raise ValueError(f"Ongeldige kaart-ID in {path}")
        
        return note_id

    # Genereer een nieuwe ID voor deze kaart.
    note_id = str(uuid4())

    #Voeg de ID toe zonder andere eigenschappen te verwijderen
    updated_metadata = metadata.copy()
    updated_metadata["id"] = note_id

    # Combineer de eigenschappen met de bestaande kaartinhoud.
    note = frontmatter.Post(content, **updated_metadata)
    print(note)

    #Bewaar de ID in de kaart voor volgende uitvoeringen.
    Path(path).write_text(
        frontmatter.dumps(note) + "\n",
        encoding="utf-8"
    )

    return note_id

def create_zettels_from_inbox(inbox_path: Path) -> None:
    """Maak zettelkaarten van verwerkte notities in de inbox."""
    # Verzamel de paden vooraf. Kaarten die we straks schrijven doen deze ronde niet mee.
    paden = sorted(inbox_path.rglob("*.md"))
    
    if not paden:
        print("Geen Markdown-notities gevonden in de inbox.")
        return 
    
    # Verzamel de embeddings in het geheugen, met de kaart-ID als sleutel.
    # Zo herschrijven we embeddings.npz één keer per run, in plaats van na elke kaart.
    nieuwe_embeddings = {}
    try:
        for path in paden:
            metadata, note = read_note(path)
            if metadata.get("status") == "processed":
                resultaat = create_zettel_from_note(note, metadata, path, inbox_path)
                if resultaat is not None:
                    # Bij een nieuwe kaart krijgen we een tuple met de ID en de embedding terug.
                    # Deze regel pakt de twee waarden uit, zodat we ze samen kunnen bewaren.
                    note_id, embedding = resultaat
                    nieuwe_embeddings[note_id] = embedding
            elif metadata.get("status") == "needs_clarification":
                move_clarify_notes(path, inbox_path.parent / "unclear")
    finally:
        # Bewaar ook het werk dat al klaar is als een latere kaart een fout veroorzaakt.
        save_embeddings(nieuwe_embeddings)


def move_clarify_notes(note_path: Path, destination_path: Path) -> None:
    """verplaats status: unclear notes naar de map unclear in obsidian"""
    destination = destination_path / note_path.name
    if destination.exists():
        print(f"Overgeslagen: {destination.name} staat al in {destination_path.name}.")
        return
    else:
        move(note_path, destination)
        print(f"Moved to '{destination.parent.name}' for clarification: {destination.name}")

def _extract_section(note: str) -> dict[str, str]:
    secties = {}
    # Gebruik elke Markdown-kop van niveau 2 als sleutel voor de tekst eronder.
    for blok in note.split("\n## ")[1:]:
            kop, _, tekst = blok.partition("\n")
            secties[kop.strip()] = tekst.strip()
    return secties

def _prepare_zettel_data(note: str, secties: dict[str, str], metadata: dict[str, any]) -> tuple[str, str | None, str | None, dict[str, any]]:
    titel = note.split("\n", 1)[0]
    originele_kern = secties.get("Kern")
    kaart_meta = metadata.copy()
    kaart_meta.pop("status") # remove status from processed card
    kaart_meta["id"] = str(uuid4())
    orgi_gedachte = secties.get("Originele gedachte")
    return titel, originele_kern, orgi_gedachte, kaart_meta

def _build_zettel_content(titel: str, kern: str, orgi_gedachte: str | None) -> str:
    return (
        f"{titel}\n\n"
        f"## Kern\n\n{kern}\n\n"
        f"## Originele gedachte\n\n{orgi_gedachte}\n\n"
        "## Connecties en context\n\n"
        "- **Gerelateerd aan** [[Onverwerkte gedachten verzamelen]] — die kaart gaat over wat er in mijn inbox belandt.\n"
        "- **Vervolg op** [[Een vast moment kiezen voor mijn inbox]] — deze kaart maakt van dat idee een proef van twee weken.\n"
        "- **Tegenstrijdig met** [[Mijn inbox elke dag leegmaken]] — die kaart stelt een dagelijks ritme voor, deze een wekelijks ritme."
    )
    
def create_zettel_from_note(note: str, metadata: dict, path: Path, inbox_path: Path) -> tuple[str, ndarray] | None:
    """Maak zettelkaarten van verwerkte notities in de inbox."""
    refine_prompt_path = "prompts/extract_core_thoughts.txt"
    secties = _extract_section(note)

    titel, originele_kern, orgi_gedachte, kaart_meta = _prepare_zettel_data(note, secties, metadata)
    embedding = embed_kaart(titel, originele_kern)
    kern = process_thought(metadata["status"], originele_kern, refine_prompt_path)
    inhoud = _build_zettel_content(titel, kern, orgi_gedachte)
    
    nieuwe_note = frontmatter.Post(inhoud, **kaart_meta)
    bestandsnaam = titel.removeprefix("# ").strip().replace("/", "-")
    nieuw_pad = inbox_path / f"{bestandsnaam or path.stem}.md"
    try:
        # Modus 'x' maakt een nieuw bestand aan als de bestandsnaam nog vrij is.
        with nieuw_pad.open("x", encoding="utf-8") as bestand:
            bestand.write(frontmatter.dumps(nieuwe_note) + "\n")
    except FileExistsError:
        print(f"Bestaat al: {nieuw_pad}")
        # None vertelt de inboxlus dat er voor dit bestand niets aan de index toe te voegen is.
        return None

    # Schrijf pas naar de JSON als de nieuwe kaart bestaat. Gebruik het doelpad van de kaart.
    # Maak het pad relatief aan de vault, zodat het bruikbaar is voor Obsidian-links.
    create_json_card(kaart_meta["id"], titel, nieuw_pad.relative_to(inbox_path.parent), kern)
    print(f"Aangemaakt: {nieuw_pad}")
    # Dezelfde kaart-ID staat nu in de Markdown en de JSON en koppelt straks ook de vector.
    return kaart_meta["id"], embedding


def create_json_card(note_id, titel, path, kern):
    # Bewaar de JSON naast read_write_notes.py, zodat de terminalmap het pad niet bepaalt.
    index_path = Path(__file__).parent / "data" / "search_index.json"

    # Zet de bestaande JSON-tekst om naar Python-gegevens, zodat eerdere kaarten behouden blijven.
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        # Bij de eerste kaart bestaat er nog geen index. Begin met een leeg kaartenwoordenboek.
        index = {"cards": {}}

    if isinstance(index, list):
        # Zet het oude lijstformaat één keer om naar een woordenboek op kaart-ID.
        # get("kern") staat toe dat een oude kaart dat veld mist. De JSON krijgt dan null.
        index = {
            "cards": {
                kaart["id"]: {
                    "path": kaart["path"],
                    "title": kaart["title"],
                    "kern": kaart.get("kern"),
                }
                for kaart in index
            }
        }

    # Met de ID als sleutel vinden we bij een zoekresultaat direct het pad en de titel terug.
    # Een nieuwe ID voegt één item toe. Een bestaande ID werkt dat item bij.
    index["cards"][note_id] = {
        # as_posix maakt van het Path-object tekst met / tussen de mappen.
        "path": path.as_posix(),
        "title": titel,
        "kern": kern,
    }

    # JSON bewaart de index als tekst. Houd accenten leesbaar en gebruik twee spaties voor inspringing.
    index_path.write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
