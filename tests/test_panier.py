from decimal import Decimal

import pytest

from soukconnect.exceptions import QuantiteInvalideError, StockInsuffisantError
from soukconnect.panier import Panier


def test_un_panier_neuf_est_vide(youssef):
    panier = Panier(youssef)
    assert panier.est_vide()
    assert panier.sous_total() == Decimal("0")


def test_ajouter_un_produit(youssef, huile):
    panier = Panier(youssef)
    panier.ajouter(huile, 2)
    assert panier.nombre_articles() == 2
    assert panier.sous_total() == Decimal("299.80")


def test_ajouter_deux_fois_le_meme_produit_cumule_la_quantite(
    youssef, huile
):
    panier = Panier(youssef)
    panier.ajouter(huile, 1)
    panier.ajouter(huile, 2)
    assert len(panier.lignes) == 1
    assert panier.quantite_de(huile) == 3


def test_on_ne_peut_pas_depasser_le_stock(youssef, huile):
    panier = Panier(youssef)
    panier.ajouter(huile, 20)

    with pytest.raises(StockInsuffisantError):
        panier.ajouter(huile, 1)

    assert panier.quantite_de(huile) == 20


def test_une_quantite_nulle_est_refusee(youssef, huile):
    panier = Panier(youssef)

    with pytest.raises(QuantiteInvalideError):
        panier.ajouter(huile, 0)


def test_le_panier_ne_reserve_pas_le_stock(youssef, huile):
    panier = Panier(youssef)
    panier.ajouter(huile, 4)
    assert huile.stock == 20


def test_retirer_une_partie_puis_tout(youssef, huile):
    panier = Panier(youssef)
    panier.ajouter(huile, 3)
    panier.retirer(huile, 1)
    assert panier.quantite_de(huile) == 2
    panier.retirer(huile)
    assert panier.est_vide()


def test_retirer_un_produit_absent(youssef, huile):
    panier = Panier(youssef)

    with pytest.raises(KeyError):
        panier.retirer(huile)


def test_changer_la_quantite(youssef, tajine):
    panier = Panier(youssef)
    panier.ajouter(tajine, 1)
    panier.changer_quantite(tajine, 4)
    assert panier.quantite_de(tajine) == 4

    with pytest.raises(StockInsuffisantError):
        panier.changer_quantite(tajine, 6)


def test_sous_total_de_plusieurs_lignes(youssef, huile, tajine):
    panier = Panier(youssef)
    panier.ajouter(huile, 2)
    panier.ajouter(tajine, 1)
    assert panier.sous_total() == Decimal("519.80")
