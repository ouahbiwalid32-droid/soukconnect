"""Service de commande : une façade qui orchestre panier, stock, paiement et événements."""

from __future__ import annotations

from soukconnect.commande import Commande
from soukconnect.depots import DepotCommandes
from soukconnect.evenements import Evenements
from soukconnect.exceptions import PaiementRefuse
from soukconnect.paiement import MoyenPaiement
from soukconnect.panier import Panier


class ServiceCommande:
    def __init__(self, commandes: DepotCommandes, evenements: Evenements):
        self._commandes = commandes
        self._evenements = evenements

    def passer_commande(self, panier: Panier, moyen: MoyenPaiement) -> Commande:
        commande = Commande.depuis_panier(panier)  # réserve le stock, vide le panier
        try:
            commande.payer(moyen)
        except PaiementRefuse:
            commande.annuler()  # on défait : le stock est libéré…
            for ligne in commande.lignes:  # … et le client retrouve son panier
                panier.ajouter(ligne.produit, ligne.quantite)
            raise
        self._commandes.ajouter(commande)
        self._evenements.publier("commande_payee", commande)  # stock bas, e-mail…
        return commande

    def expedier(self, numero: str) -> Commande:
        commande = self._commandes.obtenir(numero)
        commande.expedier()
        return commande

    def annuler(self, numero: str) -> Commande:
        commande = self._commandes.obtenir(numero)
        commande.annuler()
        return commande