"""Stratégies de calcul des frais de livraison."""

import unicodedata
from decimal import Decimal


class LivraisonParVille:
    """Calcule les frais de livraison selon la ville du client."""

    def calculer(self, ville: str) -> Decimal:
        """Retourne les frais correspondant à la ville."""

        ville_normalisee = unicodedata.normalize("NFD", ville)
        ville_normalisee = "".join(
            caractere
            for caractere in ville_normalisee
            if unicodedata.category(caractere) != "Mn"
        ).lower().strip()

        if ville_normalisee in {"casablanca", "rabat"}:
            return Decimal("25")

        return Decimal("35")
