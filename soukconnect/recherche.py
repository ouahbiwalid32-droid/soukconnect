"""Recherche par mots-clés à l'aide d'un index inversé."""

from soukconnect.outils import mots_normalises
from soukconnect.produit import Produit


MOTS_IGNORES = {
    "de", "la", "le", "les", "du", "des",
    "un", "une", "en", "et", "a", "au", "aux",
    "pour", "sur", "avec", "l", "d",
}


class IndexTexte:
    """Associe chaque mot aux produits qui le contiennent."""

    def __init__(self):
        self._index: dict[str, list[Produit]] = {}
        self._skus_indexes: set[str] = set()

    def indexer(self, produit: Produit) -> None:
        """Ajoute un produit dans l'index inversé."""

        if produit.sku in self._skus_indexes:
            return

        self._skus_indexes.add(produit.sku)

        mots = set(mots_normalises(produit.nom)) - MOTS_IGNORES

        for mot in mots:
            if mot not in self._index:
                self._index[mot] = []

            # Le produit le plus récemment indexé apparaît en premier.
            self._index[mot].insert(0, produit)

    def rechercher(self, texte: str) -> list[Produit]:
        """Retourne les produits contenant tous les mots recherchés."""

        mots = list(dict.fromkeys(mots_normalises(texte)))
        mots = [mot for mot in mots if mot not in MOTS_IGNORES]

        if not mots:
            return []

        # Un mot absent suffit pour conclure qu'il n'y a aucun résultat.
        if any(mot not in self._index for mot in mots):
            return []

        premiers_resultats = self._index[mots[0]]
        autres_skus = [
            {produit.sku for produit in self._index[mot]}
            for mot in mots[1:]
        ]

        return [
            produit
            for produit in premiers_resultats
            if all(produit.sku in skus for skus in autres_skus)
        ]
