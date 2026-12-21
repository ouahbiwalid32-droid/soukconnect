"""US-36 · Frais de livraison par ville (Strategy)."""

from decimal import Decimal

import pytest
from soukconnect.livraison import LivraisonParVille

from soukconnect.client import Client
from soukconnect.commande import Commande
from soukconnect.panier import Panier


def commande_pour(ville: str, produit, quantite: int = 1) -> Commande:
    panier = Panier(Client("Client", "client@example.ma", ville))
    panier.ajouter(produit, quantite)
    return Commande.depuis_panier(panier, livraison=LivraisonParVille())


@pytest.mark.parametrize(
    "ville, frais",
    [("Casablanca", "25"), ("rabat", "25"), ("Fès", "35"), ("Settat", "35")],
)
def test_scenario_frais_selon_la_ville(huile, ville, frais):
    assert commande_pour(ville, huile).frais_livraison() == Decimal(frais)


def test_scenario_la_gratuite_reste_prioritaire(huile):
    assert commande_pour("Casablanca", huile, quantite=4).frais_livraison() == 0  # 599,60 DH


def test_scenario_produit_numerique_sans_frais(atelier_en_ligne):
    assert commande_pour("Casablanca", atelier_en_ligne).frais_livraison() == 0
