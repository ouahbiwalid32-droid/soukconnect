"""US-32 · Alerte de stock bas (Observer)."""

from decimal import Decimal

from soukconnect.alerte_stock import Alerte, AlerteStock

from soukconnect.commande import Commande
from soukconnect.evenements import Evenements
from soukconnect.paiement import PaiementLivraison
from soukconnect.panier import Panier
from soukconnect.produit import ProduitEnStock


def test_scenario_le_stock_passe_sous_le_seuil(youssef, mogador):
    huile = ProduitEnStock("ARG-250", "Huile d'argan", Decimal("149.90"), 6, mogador)
    bus, alerte = Evenements(), AlerteStock(seuil=5)
    bus.abonner("commande_payee", alerte.sur_commande_payee)

    panier = Panier(youssef)
    panier.ajouter(huile, 2)  # 6 − 2 = 4 < 5
    commande = Commande.depuis_panier(panier)
    commande.payer(PaiementLivraison())
    bus.publier("commande_payee", commande)

    assert alerte.alertes == [Alerte("Coopérative Argan Mogador", "ARG-250", 4)]


def test_scenario_pas_d_alerte_au_dessus_du_seuil(youssef, huile):
    bus, alerte = Evenements(), AlerteStock(seuil=5)
    bus.abonner("commande_payee", alerte.sur_commande_payee)
    panier = Panier(youssef)
    panier.ajouter(huile, 1)  # 20 − 1 = 19
    bus.publier("commande_payee", Commande.depuis_panier(panier))
    assert alerte.alertes == []


def test_plusieurs_abonnes_recoivent_le_meme_evenement():
    bus, recus = Evenements(), []
    bus.abonner("commande_payee", lambda c: recus.append(("stock", c)))
    bus.abonner("commande_payee", lambda c: recus.append(("e-mail", c)))
    bus.publier("commande_payee", "SC-1001")
    bus.publier("evenement_sans_abonne", "rien")
    assert recus == [("stock", "SC-1001"), ("e-mail", "SC-1001")]
