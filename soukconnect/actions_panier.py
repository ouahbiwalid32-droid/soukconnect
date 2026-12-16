"""Annuler et rétablir les actions du panier : patterns Command et pile LIFO."""

from __future__ import annotations

from typing import Protocol

from soukconnect.panier import Panier
from soukconnect.pile import Pile
from soukconnect.produit import Produit


class Action(Protocol):
    description: str

    def executer(self) -> None: ...

    def annuler(self) -> None: ...


class AjouterArticle:
    def __init__(self, panier: Panier, produit: Produit, quantite: int = 1):
        self.panier, self.produit, self.quantite = panier, produit, quantite
        self.description = f"Ajout de {quantite} × {produit.nom}"

    def executer(self) -> None:
        self.panier.ajouter(self.produit, self.quantite)

    def annuler(self) -> None:
        self.panier.retirer(self.produit, self.quantite)


class RetirerArticle:
    """Retire toute la ligne ; annuler() la remet avec la même quantité."""

    def __init__(self, panier: Panier, produit: Produit):
        self.panier, self.produit = panier, produit
        self.description = f"Retrait de {produit.nom}"
        self._quantite_retiree = 0

    def executer(self) -> None:
        # Mémoriser la quantité avant de retirer le produit.
        self._quantite_retiree = self.panier.quantite_de(self.produit)

        # Retirer toute la ligne du panier.
        self.panier.retirer(self.produit)

    def annuler(self) -> None:
        # Restaurer le produit avec son ancienne quantité.
        self.panier.ajouter(self.produit, self._quantite_retiree)


class ChangerQuantite:
    """Change la quantité et permet de restaurer l'ancienne."""

    def __init__(
        self,
        panier: Panier,
        produit: Produit,
        nouvelle_quantite: int,
    ):
        self.panier, self.produit = panier, produit
        self.nouvelle = nouvelle_quantite
        self.description = f"Quantité de {produit.nom} passée à {nouvelle_quantite}"
        self._ancienne = 0

    def executer(self) -> None:
        # Mémoriser l'ancienne quantité.
        self._ancienne = self.panier.quantite_de(self.produit)

        # Appliquer la nouvelle quantité.
        self.panier.changer_quantite(self.produit, self.nouvelle)

    def annuler(self) -> None:
        # Restaurer l'ancienne quantité.
        self.panier.changer_quantite(self.produit, self._ancienne)


class Historique:
    """Deux piles : les actions annulables et les actions rétablissables."""

    def __init__(self) -> None:
        self._annulables: Pile[Action] = Pile()
        self._retablissables: Pile[Action] = Pile()

    def executer(self, action: Action) -> None:
        action.executer()  # si l'action échoue, rien n'est empilé
        self._annulables.empiler(action)
        self._retablissables.vider()  # une nouvelle action efface le « futur »

    def annuler(self) -> str | None:
        if self._annulables.est_vide():
            return None
        action = self._annulables.depiler()
        action.annuler()
        self._retablissables.empiler(action)
        return action.description

    def retablir(self) -> str | None:
        if self._retablissables.est_vide():
            return None
        action = self._retablissables.depiler()
        action.executer()
        self._annulables.empiler(action)
        return action.description

    def peut_annuler(self) -> bool:
        return not self._annulables.est_vide()

    def peut_retablir(self) -> bool:
        return not self._retablissables.est_vide()
