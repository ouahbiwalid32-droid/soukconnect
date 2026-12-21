"""US-35 · Export des ventes d'une coopérative (Template Method)."""

from decimal import Decimal

from soukconnect.export_ventes import ExportCSV, ExportTexte

from soukconnect.commande import Commande
from soukconnect.paiement import PaiementLivraison
from soukconnect.panier import Panier
from soukconnect.produit import ProduitEnStock


def test_scenario_export_csv_des_ventes_payees(youssef, mogador, huile, tajine):
    panier = Panier(youssef)
    panier.ajouter(huile, 2)  # coopérative Mogador
    panier.ajouter(tajine, 1)  # sans coopérative : exclu
    payee = Commande.depuis_panier(panier)
    payee.payer(PaiementLivraison())

    panier.ajouter(huile, 1)
    en_attente = Commande.depuis_panier(panier)  # pas encore payée : exclue

    csv = ExportCSV().exporter([payee, en_attente], mogador.nom)
    assert csv.splitlines() == ["commande;sku;quantite;montant", f"{payee.numero};ARG-250;2;299.80"]


def test_scenario_resume_texte(youssef, mogador):
    amlou = ProduitEnStock("ARG-310", "Amlou", Decimal("89.00"), 10, mogador)
    panier = Panier(youssef)
    panier.ajouter(amlou, 3)
    commande = Commande.depuis_panier(panier)
    commande.payer(PaiementLivraison())
    resume = ExportTexte().exporter([commande], mogador.nom)
    assert resume == "1 ligne(s) vendue(s), total 267.00 DH"
