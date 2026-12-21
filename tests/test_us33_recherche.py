"""US-33 · Recherche par mots-clés (index inversé)."""

from decimal import Decimal

import pytest
from soukconnect.recherche import IndexTexte

from soukconnect.produit import ProduitEnStock


@pytest.fixture
def index() -> IndexTexte:
    index = IndexTexte()
    for sku, nom in [
        ("ARG-250", "Huile d'argan cosmétique 250 ml"),
        ("ARG-260", "Huile d'argan alimentaire 250 ml"),
        ("POT-12", "Tajine de Safi émaillé"),
        ("THE-01", "Théière en cuivre"),
    ]:
        index.indexer(ProduitEnStock(sku, nom, Decimal("100"), 1))
    return index


def test_scenario_un_mot(index):
    assert [p.sku for p in index.rechercher("argan")] == ["ARG-260", "ARG-250"]


def test_scenario_plusieurs_mots_tous_requis(index):
    assert [p.sku for p in index.rechercher("argan alimentaire")] == ["ARG-260"]


def test_scenario_sans_tenir_compte_des_accents_ni_des_majuscules(index):
    assert [p.sku for p in index.rechercher("THEIERE")] == ["THE-01"]
    assert [p.sku for p in index.rechercher("emaille")] == ["POT-12"]


def test_scenario_aucun_resultat(index):
    assert index.rechercher("babouches") == []
    assert index.rechercher("de la") == []  # uniquement des mots ignorés
