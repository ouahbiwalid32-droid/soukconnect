"""Arbre binaire de recherche (ABR) des produits, ordonné par prix."""

from __future__ import annotations

from decimal import Decimal

from soukconnect.produit import Produit


class _Noeud:
    __slots__ = ("droite", "gauche", "prix", "produits")

    def __init__(self, produit: Produit):
        self.prix = produit.prix
        self.produits = [produit]  # les produits de même prix partagent un nœud
        self.gauche: _Noeud | None = None  # prix plus petits
        self.droite: _Noeud | None = None  # prix plus grands


class ArbrePrix:
    """Insertion et recherche en O(h), h = hauteur : O(log n) si l'arbre reste équilibré."""

    def __init__(self) -> None:
        self._racine: _Noeud | None = None
        self._taille = 0

    def inserer(self, produit: Produit) -> None:
        """Version itérative : pas de limite de récursion, même sur un arbre dégénéré."""
        self._taille += 1

        if self._racine is None:
            self._racine = _Noeud(produit)
            return

        noeud = self._racine

        while True:
            if produit.prix == noeud.prix:
                noeud.produits.append(produit)
                return

            if produit.prix < noeud.prix:
                if noeud.gauche is None:
                    noeud.gauche = _Noeud(produit)
                    return
                noeud = noeud.gauche
            else:
                if noeud.droite is None:
                    noeud.droite = _Noeud(produit)
                    return
                noeud = noeud.droite

    def rechercher_intervalle(self, prix_min: Decimal, prix_max: Decimal) -> list[Produit]:
        """Produits dont le prix est dans [prix_min, prix_max], triés : O(h + k)."""
        resultat: list[Produit] = []
        pile: list[_Noeud] = []
        noeud = self._racine

        while pile or noeud is not None:
            # Descendre à gauche tant que des prix >= prix_min peuvent s'y trouver.
            while noeud is not None:
                if noeud.prix >= prix_min:
                    pile.append(noeud)
                    noeud = noeud.gauche
                else:
                    noeud = noeud.droite

            if not pile:
                break

            # Visiter le plus petit nœud en attente.
            noeud = pile.pop()

            if noeud.prix > prix_max:
                break

            resultat.extend(noeud.produits)
            noeud = noeud.droite

        return resultat

    def minimum(self) -> Decimal | None:
        """Le plus petit prix : on descend toujours à gauche. None si vide."""
        if self._racine is None:
            return None

        noeud = self._racine

        while noeud.gauche is not None:
            noeud = noeud.gauche

        return noeud.prix

    def maximum(self) -> Decimal | None:
        """Le plus grand prix : on descend toujours à droite. None si vide."""
        if self._racine is None:
            return None

        noeud = self._racine

        while noeud.droite is not None:
            noeud = noeud.droite

        return noeud.prix

    def hauteur(self) -> int:
        """Nombre de niveaux (0 si vide), sans récursion."""
        if self._racine is None:
            return 0

        hauteur_max = 0
        pile = [(self._racine, 1)]

        while pile:
            noeud, niveau = pile.pop()
            hauteur_max = max(hauteur_max, niveau)

            if noeud.gauche is not None:
                pile.append((noeud.gauche, niveau + 1))

            if noeud.droite is not None:
                pile.append((noeud.droite, niveau + 1))

        return hauteur_max

    def __len__(self) -> int:
        return self._taille


def filtrer_lineaire(
    produits: list[Produit], prix_min: Decimal, prix_max: Decimal
) -> list[Produit]:
    """La version naïve : tout parcourir, garder ceux qui conviennent, puis trier."""
    trouves = [p for p in produits if prix_min <= p.prix <= prix_max]
    return sorted(trouves, key=lambda p: p.prix)
