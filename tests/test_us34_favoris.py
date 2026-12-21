"""US-34 · Liste de favoris."""

from decimal import Decimal

import pytest
from soukconnect.favoris import TAILLE_MAXIMALE, ListeFavoris, ListeFavorisPleine

from soukconnect.produit import ProduitEnStock


def test_scenario_ajouter_puis_retirer(huile, tajine):
    favoris = ListeFavoris()
    favoris.ajouter(huile)
    favoris.ajouter(tajine)
    assert favoris.produits() == [huile, tajine]  # ordre d'ajout conservé
    favoris.retirer(huile)
    assert huile not in favoris


def test_scenario_pas_de_doublon(huile):
    favoris = ListeFavoris()
    assert favoris.ajouter(huile) is True
    assert favoris.ajouter(huile) is False
    assert len(favoris.produits()) == 1


def test_scenario_liste_pleine():
    favoris = ListeFavoris()
    for i in range(TAILLE_MAXIMALE):
        favoris.ajouter(ProduitEnStock(f"FAV-{i:03d}", f"Produit {i}", Decimal("10"), 1))
    with pytest.raises(ListeFavorisPleine):
        favoris.ajouter(ProduitEnStock("FAV-999", "Un de trop", Decimal("10"), 1))
