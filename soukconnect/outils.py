"""Fonctions utilitaires partagées par tout le projet."""

import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal

CENTIME = Decimal("0.01")


def arrondir(montant: Decimal) -> Decimal:
    """Arrondit un montant au centime, à la manière d'une caisse (0,005 → 0,01)."""
    return montant.quantize(CENTIME, rounding=ROUND_HALF_UP)


def formater_prix(montant: Decimal) -> str:
    """Affiche un montant en dirhams : Decimal("1249.5") → "1 249,50 DH"."""
    texte = f"{arrondir(montant):,.2f}"  # "1,249.50" (format anglais)
    texte = texte.replace(",", " ").replace(".", ",")  # "1 249,50" (format français)
    return f"{texte} DH"


def sans_accents(texte: str) -> str:
    """« Théière en cuivre » → « Theiere en cuivre » : comparer sans les accents."""
    decompose = unicodedata.normalize("NFD", texte)
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn")


def mots_normalises(texte: str) -> list[str]:
    """« L'Huile d'Argan » → ['l', 'huile', 'd', 'argan'] : minuscules, sans accents."""
    return re.findall(r"[a-z0-9]+", sans_accents(texte).lower())
