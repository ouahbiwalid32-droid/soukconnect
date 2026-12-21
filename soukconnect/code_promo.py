
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal


class CodePromoInvalideError(Exception):
    pass


class CodePromo:
    def __init__(
        self,
        code: str,
        pourcentage: int,
        expire_le: date | None = None,
        montant_minimum: Decimal | None = None,
    ):
        code = code.strip().upper()

        if not 1 <= pourcentage <= 50:
            raise ValueError("Le pourcentage doit être entre 1 et 50.")

        if not re.fullmatch(r"[A-Z0-9]{3,}", code):
            raise ValueError("Le code promo est invalide.")

        self.code = code
        self.pourcentage = pourcentage
        self.expire_le = expire_le
        self.montant_minimum = montant_minimum

    def remise(self, montant: Decimal, aujourd_hui: date) -> Decimal:
        if self.expire_le is not None and aujourd_hui > self.expire_le:
            raise CodePromoInvalideError("Ce code promo est expiré.")

        if (
            self.montant_minimum is not None
            and montant < self.montant_minimum
        ):
            raise CodePromoInvalideError(
                "Le montant minimum requis pour ce code promo n'est pas atteint."
            )

        montant_remise = montant * Decimal(self.pourcentage) / Decimal("100")

        return montant_remise.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )
