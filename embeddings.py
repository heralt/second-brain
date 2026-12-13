from pathlib import Path
from functools import cache
from tempfile import TemporaryDirectory

import numpy as np


model_path = Path(__file__).resolve().parent / "Models/HuggingFace/BAAI/bge-m3"

@cache 
def get_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(str(model_path), local_files_only=True)


def embed_kaart(titel: str, kern:str):
    model = get_model()
    
    return model.encode(f"{titel}\n\n {kern}", normalize_embeddings=True)


def save_embeddings(nieuwe_embeddings: dict[str, np.ndarray]) -> None:
    # De inboxlus geeft een woordenboek mee. Elke kaart-ID wijst naar één embedding.
    # Zonder nieuwe embeddings hoeven we het bestaande bestand niet te lezen of te herschrijven.
    if not nieuwe_embeddings:
        return

    # __file__ is het pad van embeddings.py. with_name kiest een bestand in dezelfde map.
    # Daardoor komt embeddings.npz op dezelfde plek, vanuit welke terminalmap je ook start.
    bestand = Path(__file__).parent / "data" / "embeddings.npz"
    per_id = {}
    if bestand.exists():
        # Laad de bestaande kaarten eerst, want savez_compressed schrijft het hele archief opnieuw.
        # Het with-blok sluit het archief af. allow_pickle=False volstaat voor tekst en getallen.
        with np.load(bestand, allow_pickle=False) as data:
            # zip koppelt ids[0] aan vectors[0], ids[1] aan vectors[1], enzovoort.
            # strict=True geeft een fout als het aantal kaart-ID's en vectoren niet gelijk is.
            per_id = dict(zip(data["ids"], data["vectors"], strict=True))

    # Voeg nieuwe ID's toe. Bij een bestaande ID vervangt de nieuwe embedding de oude.
    per_id.update(nieuwe_embeddings)

    # Sleutels en waarden uit hetzelfde woordenboek staan in dezelfde volgorde.
    # Zo blijft de ID op positie i gekoppeld aan de vector op positie i.
    kaart_ids = np.asarray(list(per_id), dtype=str)

    # stack maakt een matrix met één rij per kaart en 1024 getallen per rij.
    # float32 gebruikt vier bytes per getal. copy=False slaat een kopie over als het type al klopt.
    vectors = np.stack(list(per_id.values())).astype(np.float32, copy=False)

    # Schrijf eerst naar een tijdelijke map op dezelfde schijf.
    # Als het schrijven mislukt, staat het vorige embeddings.npz nog op zijn plek.
    with TemporaryDirectory(dir=bestand.parent) as tijdelijke_map:
        tijdelijk_bestand = Path(tijdelijke_map) / bestand.name
        # De namen ids en vectors zijn de sleutels die np.load straks teruggeeft.
        np.savez_compressed(tijdelijk_bestand, ids=kaart_ids, vectors=vectors)
        # Zet het complete archief op zijn definitieve plek. Het with-blok ruimt de tijdelijke map op.
        tijdelijk_bestand.replace(bestand)
