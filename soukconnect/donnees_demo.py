"""Données de démonstration : coopératives, catégories et produits fictifs."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from soukconnect.alerte_stock import AlerteStock
from soukconnect.assistant import AssistantClient
from soukconnect.catalogue import Catalogue
from soukconnect.categories import Categorie
from soukconnect.cooperative import Cooperative
from soukconnect.depots import DepotCommandes, DepotPaniers
from soukconnect.evenements import Evenements
from soukconnect.fabrique_paiement import MoyenPaiementFactory
from soukconnect.paiement import PasserelleSimulee
from soukconnect.produit import Produit, ProduitEnStock, ProduitNumerique, ProduitSurMesure
from soukconnect.service_catalogue import ServiceCatalogue
from soukconnect.service_commande import ServiceCommande

DOSSIER_FAQ = Path(__file__).resolve().parent.parent / "donnees" / "faq"


@dataclass
class Etat:
    """Tout ce dont l'API a besoin, créé une fois au démarrage puis injecté."""

    catalogue: ServiceCatalogue
    paniers: DepotPaniers
    commandes: DepotCommandes
    service_commande: ServiceCommande
    paiements: MoyenPaiementFactory
    assistant: AssistantClient
    alertes: AlerteStock


def creer_catalogue() -> tuple[Catalogue, Categorie]:
    mogador = Cooperative("Coopérative Argan Mogador", "Essaouira")
    fakhar = Cooperative("Coopérative Fakhar Safi", "Safi")
    zarbia = Cooperative("Coopérative Zarbia Azilal", "Azilal")
    jeld = Cooperative("Coopérative Jeld Fès", "Fès")

    racine = Categorie("Catalogue")
    terroir = racine.ajouter_sous_categorie("Terroir")
    argan = terroir.ajouter_sous_categorie("Argan")
    huiles, amlou = argan.ajouter_sous_categorie("Huiles"), argan.ajouter_sous_categorie("Amlou")
    deco = racine.ajouter_sous_categorie("Décoration")
    poterie, tapis = deco.ajouter_sous_categorie("Poterie"), deco.ajouter_sous_categorie("Tapis")
    maroquinerie = racine.ajouter_sous_categorie("Maroquinerie")
    ateliers = racine.ajouter_sous_categorie("Ateliers en ligne")

    kg = Decimal
    produits: list[tuple[Categorie, Produit]] = [
        (huiles, ProduitEnStock("ARG-250", "Huile d'argan cosmétique 250 ml", kg("149.90"), 40, mogador, kg("0.4"))),
        (huiles, ProduitEnStock("ARG-260", "Huile d'argan alimentaire 250 ml", kg("139.00"), 25, mogador, kg("0.4"))),
        (huiles, ProduitEnStock("ARG-500", "Huile d'argan cosmétique 500 ml", kg("269.00"), 6, mogador, kg("0.7"))),
        (amlou, ProduitEnStock("ARG-310", "Amlou aux amandes 300 g", kg("89.00"), 30, mogador, kg("0.4"))),
        (poterie, ProduitEnStock("POT-12", "Tajine de Safi émaillé", kg("220.00"), 8, fakhar, kg("2.5"))),
        (poterie, ProduitEnStock("POT-20", "Service à thé en céramique", kg("340.00"), 4, fakhar, kg("1.8"))),
        (tapis, ProduitEnStock("TAP-01", "Tapis Azilal 2 × 1 m", kg("1200.00"), 3, zarbia, kg("5"))),
        (tapis, ProduitSurMesure("TAP-90", "Tapis Azilal sur mesure", kg("2400.00"), 21, kg("6"), zarbia)),
        (maroquinerie, ProduitEnStock("CUI-07", "Babouches en cuir de Fès", kg("180.00"), 15, jeld, kg("0.6"))),
        (maroquinerie, ProduitEnStock("CUI-15", "Sac en cuir tanné à la main", kg("650.00"), 5, jeld, kg("0.9"))),
        (ateliers, ProduitNumerique("ATL-01", "Atelier en ligne : initiation au tissage", kg("150.00"), zarbia)),
        (ateliers, ProduitNumerique("ATL-02", "Guide des recettes à l'argan", kg("49.00"), mogador)),
    ]  # fmt: skip
    catalogue = Catalogue()
    for categorie, produit in produits:
        categorie.ajouter_produit(produit)
        catalogue.ajouter(produit)
        produit.cooperative.publier(produit)
    return catalogue, racine


def creer_etat_demo() -> Etat:
    catalogue, categories = creer_catalogue()
    commandes, evenements, alertes = DepotCommandes(), Evenements(), AlerteStock()
    evenements.abonner("commande_payee", alertes.sur_commande_payee)  # Observer (US-32)
    return Etat(
        catalogue=ServiceCatalogue(catalogue, categories),
        paniers=DepotPaniers(),
        commandes=commandes,
        service_commande=ServiceCommande(commandes, evenements),
        paiements=MoyenPaiementFactory(PasserelleSimulee()),
        assistant=AssistantClient.depuis_dossier(DOSSIER_FAQ),
        alertes=alertes,
    )