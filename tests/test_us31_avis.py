"""US-31 · Avis clients. Un test par scénario Gherkin."""

from decimal import Decimal

import pytest

from soukconnect.avis import AvisRefuse, ServiceAvis
from soukconnect.client import Client
from soukconnect.commande import Commande
from soukconnect.paiement import PaiementLivraison
from soukconnect.panier import Panier


def commande_livree(client, produit) -> Commande:
    panier = Panier(client)
    panier.ajouter(produit)
    commande = Commande.depuis_panier(panier)
    commande.payer(PaiementLivraison())
    commande.expedier()
    commande.livrer()
    return commande


def test_scenario_un_client_livre_note_le_produit(youssef, huile):
    service = ServiceAvis()
    commandes = [commande_livree(youssef, huile)]
    service.publier(youssef, huile, 5, "Huile parfumée, livraison rapide", commandes)
    assert service.note_moyenne(huile) == Decimal("5.0")


def test_scenario_un_client_non_livre_ne_peut_pas_noter(youssef, huile):
    with pytest.raises(AvisRefuse, match="reçu"):
        ServiceAvis().publier(youssef, huile, 4, "Pas encore reçu", commandes=[])


@pytest.mark.parametrize("note", [0, 6])
def test_scenario_note_hors_limites(youssef, huile, note):
    with pytest.raises(AvisRefuse):
        ServiceAvis().publier(youssef, huile, note, "…", [commande_livree(youssef, huile)])


def test_scenario_un_seul_avis_par_client_et_par_produit(youssef, huile):
    service, commandes = ServiceAvis(), [commande_livree(youssef, huile)]
    service.publier(youssef, huile, 5, "Très bien", commandes)
    with pytest.raises(AvisRefuse, match="seul avis"):
        service.publier(youssef, huile, 1, "Je change d'avis", commandes)


def test_scenario_un_avis_signale_trois_fois_est_masque(youssef, huile):
    service = ServiceAvis()
    avis = service.publier(youssef, huile, 1, "Arnaque !", [commande_livree(youssef, huile)])
    for i in range(3):
        service.signaler(avis, Client(f"Client {i}", f"c{i}@example.ma", "Fès"))
    assert service.avis_visibles(huile) == []
    assert service.note_moyenne(huile) is None


def test_la_moyenne_est_arrondie_au_dixieme(youssef, huile):
    service = ServiceAvis()
    fatima = Client("Fatima", "fatima@example.ma", "Essaouira")
    amine = Client("Amine", "amine@example.ma", "Settat")
    for client, note in [(youssef, 5), (fatima, 4), (amine, 4)]:
        service.publier(client, huile, note, "", [commande_livree(client, huile)])
    assert service.note_moyenne(huile) == Decimal("4.3")
