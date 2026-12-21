"""Fixtures partagées : pytest les injecte dans tout test qui les nomme en paramètre."""

from decimal import Decimal

import pytest

from soukconnect.client import Client
from soukconnect.commande import Commande
from soukconnect.cooperative import Cooperative
from soukconnect.panier import Panier
from soukconnect.produit import ProduitEnStock, ProduitNumerique, ProduitSurMesure


@pytest.fixture
def mogador() -> Cooperative:
    return Cooperative("Coopérative Argan Mogador", "Essaouira")


@pytest.fixture
def youssef() -> Client:
    return Client("Youssef Alaoui", "youssef@example.ma", "Casablanca")


@pytest.fixture
def huile(mogador) -> ProduitEnStock:  # une fixture peut en utiliser une autre
    return ProduitEnStock("ARG-250", "Huile d'argan 250 ml", Decimal("149.90"), 20, mogador)


@pytest.fixture
def tajine() -> ProduitEnStock:
    return ProduitEnStock("POT-12", "Tajine de Safi", Decimal("220.00"), 5, poids_kg=Decimal("2.5"))


@pytest.fixture
def tapis_sur_mesure() -> ProduitSurMesure:
    return ProduitSurMesure("TAP-90", "Tapis Azilal sur mesure", Decimal("2400"), 21, Decimal("6"))


@pytest.fixture
def atelier_en_ligne() -> ProduitNumerique:
    return ProduitNumerique("ATL-01", "Atelier en ligne : initiation au tissage", Decimal("150"))


@pytest.fixture
def panier_rempli(youssef, huile, tajine) -> Panier:
    panier = Panier(youssef)
    panier.ajouter(huile, 2)  # 299,80 DH
    panier.ajouter(tajine, 1)  # 220,00 DH
    return panier


@pytest.fixture
def commande_en_attente(panier_rempli) -> Commande:
    return Commande.depuis_panier(panier_rempli)  # 519,80 DH : livraison offerte
