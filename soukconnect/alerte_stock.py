"""Surveillance du stock bas avec le pattern Observer."""

from dataclasses import dataclass

from soukconnect.produit import ProduitEnStock


@dataclass(frozen=True)
class Alerte:
    cooperative: str
    sku: str
    stock_restant: int


class AlerteStock:
    """Observe les commandes payées et détecte les stocks faibles."""

    def __init__(self, seuil: int = 5):
        if isinstance(seuil, bool) or not isinstance(seuil, int) or seuil < 0:
            raise ValueError("Le seuil doit être un entier positif ou nul")

        self.seuil = seuil
        self.alertes: list[Alerte] = []

    def sur_commande_payee(self, commande) -> None:
        """Vérifie le stock des produits d'une commande payée."""

        for ligne in commande.lignes:
            produit = ligne.produit

            if not isinstance(produit, ProduitEnStock):
                continue

            if produit.stock < self.seuil:
                cooperative = produit.cooperative

                if cooperative is None:
                    continue

                alerte = Alerte(
                    cooperative=cooperative.nom,
                    sku=produit.sku,
                    stock_restant=produit.stock,
                )

                if alerte not in self.alertes:
                    self.alertes.append(alerte)
