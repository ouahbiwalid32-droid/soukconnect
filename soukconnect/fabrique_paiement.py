"""Factory : l'API reçoit un code (« carte », « livraison »…), la fabrique crée le bon objet."""

from __future__ import annotations

from collections.abc import Callable

from soukconnect.paiement import (
    MoyenPaiement,
    PaiementCarte,
    PaiementLivraison,
    PaiementMobile,
    PaiementVirement,
    PasserelleBancaire,
)

Fabricant = Callable[[dict[str, str]], MoyenPaiement]


class MoyenPaiementFactory:
    def __init__(self, passerelle: PasserelleBancaire):
        self._fabricants: dict[str, Fabricant] = {
            "carte": lambda d: PaiementCarte(d.get("numero_carte", ""), passerelle),
            "virement": lambda d: PaiementVirement(),
            "livraison": lambda d: PaiementLivraison(),
            "mobile": lambda d: PaiementMobile(d.get("telephone", "")),
        }

    def enregistrer(self, code: str, fabricant: Fabricant) -> None:
        """Ouvert à l'extension : un nouveau moyen = un appel, sans toucher à l'API."""
        self._fabricants[code] = fabricant

    def creer(self, code: str, details: dict[str, str]) -> MoyenPaiement:
        if code not in self._fabricants:
            raise ValueError(f"Moyen de paiement inconnu : {code}")
        return self._fabricants[code](details)

    def codes(self) -> list[str]:
        return sorted(self._fabricants)