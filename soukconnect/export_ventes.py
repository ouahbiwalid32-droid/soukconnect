"""Export des ventes avec le patron de conception Template Method."""

from abc import ABC, abstractmethod
from decimal import Decimal

from soukconnect.commande import Commande, StatutCommande


class ExportVentes(ABC):
    """Définit les étapes communes à tous les formats d'export."""

    def exporter(self, commandes: list[Commande], nom_cooperative: str) -> str:
        lignes = []

        for commande in commandes:
            if commande.statut != StatutCommande.PAYEE:
                continue

            for ligne in commande.lignes:
                cooperative = ligne.produit.cooperative

                if cooperative is None or cooperative.nom != nom_cooperative:
                    continue

                montant = ligne.prix_unitaire * ligne.quantite

                lignes.append(
                    (commande.numero, ligne.produit.sku, ligne.quantite, montant)
                )

        return self._generer(lignes)

    @abstractmethod
    def _generer(self, lignes: list[tuple]) -> str:
        """Génère le contenu dans le format choisi."""


class ExportCSV(ExportVentes):
    """Exporte les ventes au format CSV avec séparateur point-virgule."""

    def _generer(self, lignes: list[tuple]) -> str:
        resultat = ["commande;sku;quantite;montant"]

        for numero, sku, quantite, montant in lignes:
            resultat.append(
                f"{numero};{sku};{quantite};{montant:.2f}"
            )

        return "\n".join(resultat)


class ExportTexte(ExportVentes):
    """Exporte un résumé textuel des ventes."""

    def _generer(self, lignes: list[tuple]) -> str:
        total = sum(
            (montant for _, _, _, montant in lignes),
            Decimal("0"),
        )

        return f"{len(lignes)} ligne(s) vendue(s), total {total:.2f} DH"
