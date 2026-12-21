"""La commande : un panier validé, avec son cycle de vie."""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from soukconnect.client import Client
from soukconnect.exceptions import (
    PanierVideError,
    StockInsuffisantError,
    TransitionInterditeError,
)
from soukconnect.paiement import MoyenPaiement, RecuPaiement
from soukconnect.panier import Panier
from soukconnect.produit import Produit
from soukconnect.remise import PolitiqueRemise, SansRemise

SEUIL_LIVRAISON_GRATUITE = Decimal("500")
FRAIS_LIVRAISON = Decimal("35")


class StatutCommande(Enum):
    EN_ATTENTE = "en attente de paiement"
    PAYEE = "payée"
    EXPEDIEE = "expédiée"
    LIVREE = "livrée"
    ANNULEE = "annulée"


# Table des transitions autorisées entre les statuts.
TRANSITIONS: dict[StatutCommande, set[StatutCommande]] = {
    StatutCommande.EN_ATTENTE: {
        StatutCommande.PAYEE,
        StatutCommande.ANNULEE,
    },
    StatutCommande.PAYEE: {
        StatutCommande.EXPEDIEE,
        StatutCommande.ANNULEE,
    },
    StatutCommande.EXPEDIEE: {
        StatutCommande.LIVREE,
    },
    StatutCommande.LIVREE: set(),
    StatutCommande.ANNULEE: set(),
}


@dataclass(frozen=True)
class LigneCommande:
    """Une ligne figée au moment de la commande : le prix ne bouge plus."""

    produit: Produit
    prix_unitaire: Decimal
    quantite: int

    def sous_total(self) -> Decimal:
        return self.prix_unitaire * self.quantite


class Commande:
    """Une commande passée par un client."""

    _numeros = itertools.count(1001)

    def __init__(
        self,
        client: Client,
        lignes: list[LigneCommande],
        remise: PolitiqueRemise | None = None,
        livraison=None,
    ):
        if not lignes:
            raise PanierVideError("Une commande contient au moins une ligne")

        self._numero = f"SC-{next(Commande._numeros)}"
        self._client = client
        self._lignes = tuple(lignes)
        self._remise = remise if remise is not None else SansRemise()
        self._livraison = livraison
        self._statut = StatutCommande.EN_ATTENTE
        self._historique = [StatutCommande.EN_ATTENTE]
        self._recu: RecuPaiement | None = None

    @classmethod
    def depuis_panier(
        cls,
        panier: Panier,
        remise: PolitiqueRemise | None = None,
        livraison=None,
    ) -> Commande:
        """Réserve le stock, crée la commande et vide le panier."""
        if panier.est_vide():
            raise PanierVideError("Le panier est vide")

        reservees: list[tuple[Produit, int]] = []

        try:
            for ligne in panier.lignes:
                ligne.produit.reserver(ligne.quantite)
                reservees.append((ligne.produit, ligne.quantite))

        except StockInsuffisantError:
            # Annulation des réservations précédentes en cas d'échec.
            for produit, quantite in reservees:
                produit.liberer(quantite)
            raise

        lignes = [
            LigneCommande(
                ligne.produit,
                ligne.produit.prix,
                ligne.quantite,
            )
            for ligne in panier.lignes
        ]

        commande = cls(panier.client, lignes, remise, livraison)
        panier.vider()

        return commande

    # --- Lecture -------------------------------------------------------------

    @property
    def numero(self) -> str:
        return self._numero

    @property
    def client(self) -> Client:
        return self._client

    @property
    def lignes(self) -> tuple[LigneCommande, ...]:
        return self._lignes

    @property
    def statut(self) -> StatutCommande:
        return self._statut

    @property
    def historique(self) -> tuple[StatutCommande, ...]:
        return tuple(self._historique)

    @property
    def recu(self) -> RecuPaiement | None:
        return self._recu

    # --- Montants ------------------------------------------------------------

    def sous_total(self) -> Decimal:
        """Calcule le montant des articles après application de la remise."""
        brut = sum(
            (ligne.sous_total() for ligne in self._lignes),
            Decimal("0"),
        )
        return self._remise.appliquer(brut)

    def poids_kg(self) -> Decimal:
        """Calcule le poids total des produits de la commande."""
        poids = (ligne.produit.poids_kg * ligne.quantite for ligne in self._lignes)
        return sum(poids, Decimal("0"))

    def frais_livraison(self) -> Decimal:
        """Calcule les frais selon le poids et le montant de la commande."""
        # Aucun produit physique : aucune expédition nécessaire.
        if self.poids_kg() == Decimal("0"):
            return Decimal("0")

        if self.sous_total() > SEUIL_LIVRAISON_GRATUITE:
            return Decimal("0")

        if self._livraison is not None:
            return self._livraison.calculer(self._client.ville)

        return FRAIS_LIVRAISON

    def total(self) -> Decimal:
        """Retourne le montant final à payer."""
        return self.sous_total() + self.frais_livraison()

    def delai_livraison_jours(self) -> int:
        """Retourne le délai du produit qui prend le plus de temps."""
        return max(
            (ligne.produit.delai_livraison_jours() for ligne in self._lignes),
            default=0,
        )

    # --- Cycle de vie --------------------------------------------------------

    def _verifier_transition(self, nouveau: StatutCommande) -> None:
        if nouveau not in TRANSITIONS[self._statut]:
            raise TransitionInterditeError(
                f"{self._numero} : impossible de passer de "
                f"« {self._statut.value} » à « {nouveau.value} »"
            )

    def _changer_statut(self, nouveau: StatutCommande) -> None:
        self._verifier_transition(nouveau)
        self._statut = nouveau
        self._historique.append(nouveau)

    # --- Paiement ------------------------------------------------------------

    def payer(self, moyen: MoyenPaiement) -> RecuPaiement:
        """
        Effectue le paiement avec un moyen respectant le contrat MoyenPaiement.

        La commande ne connaît pas les détails du moyen de paiement.
        """
        # Vérifier la transition avant de lancer le paiement.
        self._verifier_transition(StatutCommande.PAYEE)

        # Le moyen de paiement reçoit le montant et retourne un reçu.
        # Si le paiement est refusé, la commande reste en attente.
        recu = moyen.payer(self.total())

        self._recu = recu
        self._changer_statut(StatutCommande.PAYEE)

        return recu

    def expedier(self) -> None:
        self._changer_statut(StatutCommande.EXPEDIEE)

    def livrer(self) -> None:
        self._changer_statut(StatutCommande.LIVREE)

    def annuler(self) -> None:
        """Annule la commande et remet les articles en stock."""
        self._changer_statut(StatutCommande.ANNULEE)

        for ligne in self._lignes:
            ligne.produit.liberer(ligne.quantite)

    def __repr__(self) -> str:
        return f"Commande({self._numero}, statut={self._statut.name}, total={self.total()})"
