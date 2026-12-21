"""Gestion des avis clients."""

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from soukconnect.commande import StatutCommande


class AvisRefuse(Exception):  # noqa: N818
    """Un avis ne respecte pas les règles métier."""


@dataclass
class Avis:
    client: object
    produit: object
    note: int
    commentaire: str
    signalements: set[str] = field(default_factory=set)

    @property
    def est_visible(self) -> bool:
        return len(self.signalements) < 3


class ServiceAvis:
    """Gestion des publications et signalements des avis."""

    def __init__(self):
        self._avis: list[Avis] = []

    def publier(
        self,
        client,
        produit,
        note: int,
        commentaire: str,
        commandes: list,
    ) -> Avis:
        if not isinstance(note, int) or isinstance(note, bool) or not 1 <= note <= 5:
            raise AvisRefuse("La note doit être comprise entre 1 et 5")

        if not isinstance(commentaire, str) or len(commentaire) > 500:
            raise AvisRefuse("Le commentaire ne doit pas dépasser 500 caractères")

        deja_note = any(
            avis.client.email == client.email and avis.produit.sku == produit.sku
            for avis in self._avis
        )
        if deja_note:
            raise AvisRefuse("Un seul avis par client et par produit est autorisé")

        commande_valide = any(
            commande.client.email == client.email
            and commande.statut == StatutCommande.LIVREE
            and any(ligne.produit.sku == produit.sku for ligne in commande.lignes)
            for commande in commandes
        )

        if not commande_valide:
            raise AvisRefuse("Seul un client qui a reçu ce produit peut le noter")

        avis = Avis(client, produit, note, commentaire)
        self._avis.append(avis)
        return avis

    def signaler(self, avis: Avis, client) -> None:
        if avis not in self._avis:
            raise AvisRefuse("Avis inconnu")

        if avis.client.email == client.email:
            raise AvisRefuse("Un client ne peut pas signaler son propre avis")

        avis.signalements.add(client.email)

    def avis_visibles(self, produit) -> list[Avis]:
        return [avis for avis in self._avis if avis.produit.sku == produit.sku and avis.est_visible]

    def note_moyenne(self, produit) -> Decimal | None:
        avis = self.avis_visibles(produit)

        if not avis:
            return None

        moyenne = sum(item.note for item in avis) / len(avis)

        return Decimal(str(moyenne)).quantize(
            Decimal("0.1"),
            rounding=ROUND_HALF_UP,
        )
