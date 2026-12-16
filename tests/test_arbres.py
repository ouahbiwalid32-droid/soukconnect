import random
from decimal import Decimal

import pytest

from soukconnect.arbre_prix import ArbrePrix, filtrer_lineaire
from soukconnect.categories import Categorie
from soukconnect.produit import ProduitEnStock, ProduitNumerique


def produit(sku: str, prix: str, stock: int = 1) -> ProduitEnStock:
    return ProduitEnStock(sku, f"Produit {sku}", Decimal(prix), stock)


@pytest.fixture
def catalogue_en_arbre() -> Categorie:
    """Terroir › Argan › Huiles / Amlou, Décoration › Poterie, Ateliers en ligne."""
    racine = Categorie("Catalogue")
    terroir = racine.ajouter_sous_categorie("Terroir")
    argan = terroir.ajouter_sous_categorie("Argan")
    huiles = argan.ajouter_sous_categorie("Huiles")
    amlou = argan.ajouter_sous_categorie("Amlou")
    poterie = racine.ajouter_sous_categorie("Décoration").ajouter_sous_categorie("Poterie")
    ateliers = racine.ajouter_sous_categorie("Ateliers en ligne")
    huiles.ajouter_produit(produit("ARG-250", "149.90", stock=10))
    huiles.ajouter_produit(produit("ARG-500", "269.00", stock=4))
    amlou.ajouter_produit(produit("ARG-310", "89.00", stock=12))
    terroir.ajouter_produit(produit("MIE-01", "180.00", stock=3))
    poterie.ajouter_produit(produit("POT-12", "220.00", stock=5))
    ateliers.ajouter_produit(ProduitNumerique("ATL-01", "Atelier tissage", Decimal("150")))
    return racine


# --- Arbre des catégories ----------------------------------------------------------------
def test_nombre_de_produits_recursif(catalogue_en_arbre):
    assert catalogue_en_arbre.nombre_produits() == 6
    assert catalogue_en_arbre.trouver("Argan").nombre_produits() == 3


def test_chemin_fil_d_ariane(catalogue_en_arbre):
    huiles = catalogue_en_arbre.trouver("Huiles")
    assert huiles.chemin() == "Catalogue › Terroir › Argan › Huiles"
    assert huiles.profondeur() == 3


def test_trouver_une_categorie_absente(catalogue_en_arbre):
    assert catalogue_en_arbre.trouver("Bijoux") is None


def test_hauteur(catalogue_en_arbre):
    assert catalogue_en_arbre.hauteur() == 3
    assert catalogue_en_arbre.trouver("Poterie").hauteur() == 0


def test_parcours_en_largeur(catalogue_en_arbre):
    assert catalogue_en_arbre.parcours_largeur()[:4] == [
        "Catalogue",
        "Terroir",
        "Décoration",
        "Ateliers en ligne",
    ]


def test_valeur_du_stock_d_une_categorie(catalogue_en_arbre):
    # 10 × 149,90 + 4 × 269,00 + 12 × 89,00 = 1 499 + 1 076 + 1 068
    assert catalogue_en_arbre.trouver("Argan").valeur_stock() == Decimal("3643.00")


def test_pas_de_doublon_parmi_les_sous_categories():
    racine = Categorie("Catalogue")
    racine.ajouter_sous_categorie("Terroir")
    with pytest.raises(ValueError):
        racine.ajouter_sous_categorie("Terroir")


def test_affichage_indente(catalogue_en_arbre):
    lignes = catalogue_en_arbre.afficher().splitlines()
    assert lignes[0] == "Catalogue (6)"
    assert "      Huiles (2)" in lignes


# --- Arbre binaire de recherche par prix ---------------------------------------------------
def arbre_de(*prix: str) -> ArbrePrix:
    arbre = ArbrePrix()
    for i, valeur in enumerate(prix):
        arbre.inserer(produit(f"ART-{i:03d}", valeur))
    return arbre


def test_un_arbre_vide():
    arbre = ArbrePrix()
    assert len(arbre) == 0
    assert arbre.hauteur() == 0
    assert arbre.minimum() is None
    assert arbre.rechercher_intervalle(Decimal("0"), Decimal("1000")) == []


def test_minimum_maximum_et_taille():
    arbre = arbre_de("220", "89", "1200", "149.90", "89")
    assert len(arbre) == 5
    assert arbre.minimum() == Decimal("89")
    assert arbre.maximum() == Decimal("1200")


def test_recherche_dans_une_fourchette_de_prix_triee():
    arbre = arbre_de("220", "89", "1200", "149.90", "300", "99.99")
    resultat = arbre.rechercher_intervalle(Decimal("100"), Decimal("300"))
    assert [p.prix for p in resultat] == [Decimal("149.90"), Decimal("220"), Decimal("300")]


def test_fourchette_sans_resultat():
    arbre = arbre_de("50", "60")
    assert arbre.rechercher_intervalle(Decimal("100"), Decimal("200")) == []


def test_un_arbre_rempli_dans_l_ordre_degenere_en_liste():
    arbre = arbre_de(*[str(prix) for prix in range(1, 501)])  # prix déjà triés
    assert arbre.hauteur() == 500  # une seule branche : h = n


def test_un_arbre_rempli_au_hasard_reste_bas():
    prix = list(range(1, 1001))
    random.Random(42).shuffle(prix)
    arbre = arbre_de(*[str(p) for p in prix])
    assert arbre.hauteur() < 40  # de l'ordre de 2,99 × log2(1 000) ≈ 30 en moyenne


@pytest.mark.parametrize("graine", range(20))
def test_l_arbre_et_le_filtre_lineaire_donnent_le_meme_resultat(graine):
    hasard = random.Random(graine)
    produits = [produit(f"ART-{i:03d}", str(hasard.randint(10, 900))) for i in range(200)]
    arbre = ArbrePrix()
    for p in produits:
        arbre.inserer(p)
    bas = Decimal(hasard.randint(10, 500))
    haut = bas + Decimal(hasard.randint(0, 400))
    obtenus = [p.prix for p in arbre.rechercher_intervalle(bas, haut)]
    attendus = [p.prix for p in filtrer_lineaire(produits, bas, haut)]
    assert obtenus == attendus
