"""Politiques de remise : le pattern Strategy (pour aller plus loin, TP3)."""

from datetime import date
from decimal import Decimal
from typing import Protocol

from soukconnect.code_promo import CodePromo
from soukconnect.outils import arrondir


class PolitiqueRemise(Protocol):
    def appliquer(self, montant: Decimal) -> Decimal:
        """Renvoie le montant après remise."""
        ...


class SansRemise:
    def appliquer(self, montant: Decimal) -> Decimal:
        return montant


class RemiseRamadan:
    TAUX = Decimal("0.15")

    def appliquer(self, montant: Decimal) -> Decimal:
        return arrondir(montant * (1 - self.TAUX))


class RemisePro:
    TAUX = Decimal("0.10")

    def appliquer(self, montant: Decimal) -> Decimal:
        return arrondir(montant * (1 - self.TAUX))

class RemiseCodePromo:
    def __init__(self, code_promo: CodePromo, aujourd_hui: date):
        self.code_promo = code_promo
        self.aujourd_hui = aujourd_hui

    def appliquer(self, montant: Decimal) -> Decimal:
        montant_remise = self.code_promo.remise(
            montant,
            self.aujourd_hui,
        )
        return arrondir(montant - montant_remise)
