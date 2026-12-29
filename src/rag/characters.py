"""Postacie scenariusza: jedna nazwa na postać (scalanie wariantów imion).

Scenariusz nazywa tę samą postać różnie, zależnie od sceny: `PROBOSZCZ` i `KSIĄDZ PROBOSZCZ`,
`MATKA` i `MATKA FILIPA`. W sieci postaci takie warianty muszą być jednym węzłem, inaczej
liczby scen i powiązania rozpadają się na kilka „osób” (krok identyfikacji postaci w przeglądzie
Labatut i Bost, 2019). Robimy to jawną tabelą, sprawdzoną ręcznie na tekście scen, a nie
dopasowaniem podobieństwa nazw: `MAŁY KURCZAK` i `KURCZAK` to dwaj różni bracia, a `MATKA`
w scenie 8 to matka Gucciego, nie Filipa.

Scalanie dotyczy grafu (`graph.py`). Chunki i ich pole `postacie` zostają bez zmian, żeby nie
zmieniać danych pod pomiarami E1–E7 (zmiana chunków = ponowny ingest).
"""

from __future__ import annotations

# Wariant nazwy → nazwa kanoniczna. Uzasadnienie każdego wpisu (ręczne sprawdzenie scen):
ALIASES = {
    "KSIĄDZ PROBOSZCZ": "PROBOSZCZ",  # sceny 2, 20, 21, 21A, 90 – ten sam proboszcz parafii
    "REKOLEKCJONISTA": "KSIĄDZ REKOLEKCJONISTA",  # scena 20: obie nazwy przy kwestiach jednej osoby
    "MATKA": "MATKA FILIPA",  # sceny w mieszkaniu Filipa, na osiedlu i w szpitalu (wyjątek niżej)
    "OJCIEC KURCZAKA": "OJCIEC KURCZAKÓW",  # scena 10: dwie etykiety kwestii jednego ojca
    "NAUCZYCIELKA": "NAUCZYCIELKA HISTORII",  # scena 58: obie etykiety tej samej nauczycielki
}

# Wyjątki zależne od sceny: (numer sceny, wariant) → nazwa kanoniczna.
SCENE_ALIASES = {
    ("1", "KSIĄDZ"): "PROBOSZCZ",  # scena 1: „Ksiądz Proboszcz kibicuje” – i zaraz kwestia KSIĄDZ
    ("8", "MATKA"): "MATKA GUCCIEGO",  # scena 8 dzieje się w domu Gucciego („Cześć mamo”)
}

# Etykiety grupowe: kwestia mówiona razem przez kilka postaci.
GROUPS = {
    "KURCZAKOWIE": ("KURCZAK", "MAŁY KURCZAK"),  # scena 10: obaj bracia naraz
}

# Etykiety, które nie są postaciami (zbiorowość bez tożsamości) – nie trafiają do grafu.
NOT_CHARACTERS = {"WSZYSCY", "TŁUM"}


def canonical_name(name: str, scene: str = "") -> str:
    """Nazwa kanoniczna jednej postaci (wielkie litery, jak w etykietach kwestii)."""
    name = " ".join(name.upper().split())
    return SCENE_ALIASES.get((scene, name)) or ALIASES.get(name, name)


def canonical_characters(names: list[str], scene: str = "") -> list[str]:
    """Postacie sceny po scaleniu wariantów: bez grup i zbiorowości, bez powtórzeń, w kolejności."""
    result: list[str] = []
    for name in names:
        upper = " ".join(name.upper().split())
        if upper in NOT_CHARACTERS:
            continue
        for member in GROUPS.get(upper, (upper,)):
            result.append(canonical_name(member, scene))
    return list(dict.fromkeys(result))
