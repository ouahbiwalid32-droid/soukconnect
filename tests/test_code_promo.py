"""Kata TDD du TP6 : tests écrits un par un, AVANT le code (rouge, vert, refactoring)."""

from datetime import date
from decimal import Decimal

import pytest

from soukconnect.code_promo import CodePromo, CodePromoInvalideError
from soukconnect.commande import Commande
from soukconnect.panier import Panier
from soukconnect.remise import RemiseCodePromo

AUJOURD_HUI = date(2026, 3, 15)
# 1. Le cas le plus simple
def test_remise_de_10_pourcent_sur_200_dh():
    assert CodePromo("BIENVENUE", 10).remise(Decimal("200"), AUJOURD_HUI) == Decimal("20.00")

# 2. L'arrondi au centime
def test_la_remise_est_arrondie_au_centime():
    assert CodePromo("BIENVENUE", 10).remise(Decimal("149.95"), AUJOURD_HUI) == Decimal("15.00")

# 3. La saisie du client est normalisée
def test_le_code_est_normalise_en_majuscules():
    assert CodePromo("  ramadan15 ", 15).code == "RAMADAN15"

# 4. Les cas d'erreur à la création
@pytest.mark.parametrize("pourcentage", [0, 51, -5])
def test_un_pourcentage_hors_limites_est_refuse(pourcentage):
    with pytest.raises(ValueError):
        CodePromo("PROMO", pourcentage)


@pytest.mark.parametrize("code", ["AB", "PROMO-10!", "UN CODE", ""])
def test_un_code_mal_forme_est_refuse(code):
    with pytest.raises(ValueError):
        CodePromo(code, 10)

# 5. La date d'expiration (bornes comprises)
def test_un_code_expire_est_refuse():
    code = CodePromo("RAMADAN15", 15, expire_le=date(2026, 3, 14))
    with pytest.raises(CodePromoInvalideError, match="expiré"):
        code.remise(Decimal("300"), AUJOURD_HUI)


def test_le_dernier_jour_le_code_est_encore_valide():
    code = CodePromo("RAMADAN15", 15, expire_le=AUJOURD_HUI)
    assert code.remise(Decimal("300"), AUJOURD_HUI) == Decimal("45.00")

# 6. Le montant minimum
def test_le_montant_minimum_doit_etre_atteint():
    code = CodePromo("GRANDPANIER", 20, montant_minimum=Decimal("500"))
    with pytest.raises(CodePromoInvalideError, match="minimum"):
        code.remise(Decimal("499.99"), AUJOURD_HUI)

# 7. Intégration avec la commande (Strategy)
def test_la_commande_accepte_un_code_promo_comme_politique_de_remise(youssef, huile):
    panier = Panier(youssef)
    panier.ajouter(huile, 2)  # 299,80 DH
    remise = RemiseCodePromo(CodePromo("BIENVENUE", 10), AUJOURD_HUI)
    commande = Commande.depuis_panier(panier, remise=remise)
    assert commande.sous_total() == Decimal("269.82")
