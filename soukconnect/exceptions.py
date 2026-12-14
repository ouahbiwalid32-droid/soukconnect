"""Exceptions métier de SoukConnect.

Une exception métier porte un nom qui parle au métier (StockInsuffisant)
plutôt qu'une erreur technique générique (ValueError).
"""


class SoukConnectError(Exception):
    """Racine de toutes les erreurs métier du projet."""


ErreurSoukConnect = SoukConnectError


class PaiementRefuse(SoukConnectError):  # noqa: N818
    """Exception levée lorsqu'un moyen de paiement refuse une transaction."""


class StockInsuffisantError(SoukConnectError):
    """La quantité demandée dépasse le stock disponible."""

    def __init__(self, sku: str, demande: int, disponible: int):
        super().__init__(
            f"Stock insuffisant pour {sku} : {demande} demandé(s), {disponible} disponible(s)"
        )
        self.sku = sku
        self.demande = demande
        self.disponible = disponible


class QuantiteInvalideError(SoukConnectError):
    """Une quantité doit être un entier strictement positif."""


class PanierVideError(SoukConnectError):
    """On ne peut pas commander un panier vide."""


class TransitionInterditeError(SoukConnectError):
    """Le statut actuel de la commande n'autorise pas cette action."""


# Alias pour conserver la compatibilité avec le TP3
TransitionInterdite = TransitionInterditeError
