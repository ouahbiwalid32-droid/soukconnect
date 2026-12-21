"""TP6 : fixtures, structure AAA et doublures de test (stub, mock, fake)."""

from decimal import Decimal
from unittest.mock import Mock

import pytest

from soukconnect.commande import StatutCommande
from soukconnect.exceptions import PaiementRefuse
from soukconnect.paiement import PaiementCarte, PasserelleBancaire, PasserelleSimulee

CARTE = "4111 1111 1111 1111"


def test_parcours_complet_aaa(commande_en_attente, huile, tajine):
    # Arrange : la fixture a déjà créé la commande (2 huiles + 1 tajine)
    passerelle = PasserelleSimulee()  # un FAKE : implémentation simplifiée mais réelle

    # Act
    recu = commande_en_attente.payer(PaiementCarte(CARTE, passerelle))
    commande_en_attente.expedier()

    # Assert
    assert commande_en_attente.statut is StatutCommande.EXPEDIEE
    assert recu.montant == Decimal("519.80")
    assert (huile.stock, tajine.stock) == (18, 4)


def test_mock_la_passerelle_est_appelee_une_fois_avec_le_bon_montant(commande_en_attente):
    passerelle = Mock(spec=PasserelleBancaire)  # un MOCK : on vérifie l'appel
    passerelle.debiter.return_value = "TX-TEST"

    commande_en_attente.payer(PaiementCarte(CARTE, passerelle))

    passerelle.debiter.assert_called_once_with("tok-1111", Decimal("519.80"))


def test_stub_un_refus_de_la_banque_laisse_la_commande_en_attente(commande_en_attente):
    passerelle = Mock(spec=PasserelleBancaire)  # un STUB : réponse imposée
    passerelle.debiter.side_effect = PaiementRefuse("Carte refusée")

    with pytest.raises(PaiementRefuse):
        commande_en_attente.payer(PaiementCarte(CARTE, passerelle))

    assert commande_en_attente.statut is StatutCommande.EN_ATTENTE
    assert commande_en_attente.recu is None


@pytest.mark.parametrize(
    "plafond, montant, accepte",
    [("1000", "999.99", True), ("1000", "1000", True), ("1000", "1000.01", False)],
    ids=["sous-le-plafond", "au-plafond", "au-dessus"],
)
def test_bornes_du_plafond_de_la_passerelle(plafond, montant, accepte):
    passerelle = PasserelleSimulee(plafond=Decimal(plafond))
    if accepte:
        assert passerelle.debiter("tok-0000", Decimal(montant)).startswith("TX-")
    else:
        with pytest.raises(PaiementRefuse):
            passerelle.debiter("tok-0000", Decimal(montant))
