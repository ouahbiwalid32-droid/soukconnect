"""Gestion d'une liste de produits favoris."""

from soukconnect.produit import Produit


TAILLE_MAXIMALE = 20


class ListeFavorisPleine(Exception):
    """Exception levée lorsque la liste de favoris est pleine."""


class ListeFavoris:
    """Liste de favoris avec une taille maximale et sans doublons."""

    def __init__(self):
        self._produits: list[Produit] = []

    def ajouter(self, produit: Produit) -> bool:
        """Ajoute un produit. Retourne False s'il est déjà présent."""

        if produit in self._produits:
            return False

        if len(self._produits) >= TAILLE_MAXIMALE:
            raise ListeFavorisPleine(
                f"La liste de favoris est limitée à {TAILLE_MAXIMALE} produits."
            )

        self._produits.append(produit)
        return True

    def retirer(self, produit: Produit) -> None:
        """Retire un produit de la liste."""

        self._produits.remove(produit)

    def produits(self) -> list[Produit]:
        """Retourne les favoris dans leur ordre d'ajout."""

        return self._produits.copy()

    def __contains__(self, produit: object) -> bool:
        return produit in self._produits

    def __len__(self) -> int:
        return len(self._produits)
