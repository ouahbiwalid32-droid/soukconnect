"""TP8 : tests d'intégration de l'API, un test par code HTTP du contrat."""

import pytest
from fastapi.testclient import TestClient

from soukconnect.api import creer_app
from soukconnect.donnees_demo import creer_etat_demo

CARTE = "4111 1111 1111 1111"


@pytest.fixture
def client() -> TestClient:
    return TestClient(creer_app(creer_etat_demo()))  # un état neuf pour chaque test


def nouveau_panier(client: TestClient, *lignes: tuple[str, int]) -> str:
    panier_id = client.post("/api/v1/paniers").json()["id"]
    for sku, quantite in lignes:
        reponse = client.post(
            f"/api/v1/paniers/{panier_id}/lignes", json={"sku": sku, "quantite": quantite}
        )
        assert reponse.status_code == 200
    return panier_id


# --- Catalogue ---------------------------------------------------------------------------
def test_200_lister_les_produits(client):
    reponse = client.get("/api/v1/produits")
    assert reponse.status_code == 200
    assert len(reponse.json()) == 12


def test_filtrer_par_fourchette_de_prix_en_centimes(client):
    produits = client.get("/api/v1/produits", params={"prixMin": 10000, "prixMax": 30000}).json()
    attendus = ["ARG-260", "ARG-250", "ATL-01", "CUI-07", "POT-12", "ARG-500"]
    assert [p["sku"] for p in produits] == attendus  # triés par prix croissant
    assert all(10000 <= p["prix"] <= 30000 for p in produits)


def test_filtrer_par_categorie_et_par_mot(client):
    produits = client.get(
        "/api/v1/produits", params={"categorie": "Argan", "q": "cosmetique"}
    ).json()
    assert [p["sku"] for p in produits] == ["ARG-250", "ARG-500"]


def test_detail_d_un_produit(client):
    huile = client.get("/api/v1/produits/ARG-250").json()
    assert huile == {
        "sku": "ARG-250",
        "nom": "Huile d'argan cosmétique 250 ml",
        "prix": 14990,
        "type": "en_stock",
        "stock": 40,
        "disponible": True,
        "categorie": "Huiles",
        "cooperative": "Coopérative Argan Mogador",
        "delai_livraison_jours": 3,
    }


def test_404_produit_inconnu(client):
    reponse = client.get("/api/v1/produits/XXX-000")
    assert reponse.status_code == 404
    assert "XXX-000" in reponse.json()["detail"]


def test_arbre_des_categories(client):
    arbre = client.get("/api/v1/categories").json()
    assert arbre["nombre_produits"] == 12
    assert [c["nom"] for c in arbre["enfants"]][0] == "Terroir"


# --- Panier ------------------------------------------------------------------------------
def test_201_creer_un_panier_puis_ajouter(client):
    reponse = client.post("/api/v1/paniers")
    assert reponse.status_code == 201
    panier_id = reponse.json()["id"]
    panier = client.post(
        f"/api/v1/paniers/{panier_id}/lignes", json={"sku": "ARG-250", "quantite": 2}
    ).json()
    assert panier["sous_total"] == 29980
    assert panier["nombre_articles"] == 2


def test_422_quantite_invalide(client):
    panier_id = nouveau_panier(client)
    reponse = client.post(
        f"/api/v1/paniers/{panier_id}/lignes", json={"sku": "ARG-250", "quantite": 0}
    )
    assert reponse.status_code == 422  # rejeté par la validation Pydantic


def test_409_stock_insuffisant(client):
    panier_id = nouveau_panier(client)
    reponse = client.post(
        f"/api/v1/paniers/{panier_id}/lignes", json={"sku": "TAP-01", "quantite": 4}
    )
    assert reponse.status_code == 409


def test_retirer_une_ligne_puis_404_si_absente(client):
    panier_id = nouveau_panier(client, ("ARG-250", 1))
    assert client.delete(f"/api/v1/paniers/{panier_id}/lignes/ARG-250").json()["lignes"] == []
    assert client.delete(f"/api/v1/paniers/{panier_id}/lignes/ARG-250").status_code == 404


def test_404_panier_inconnu(client):
    assert client.get("/api/v1/paniers/inexistant").status_code == 404


# --- Commandes ---------------------------------------------------------------------------
def test_201_passer_commande_par_carte(client):
    panier_id = nouveau_panier(client, ("ARG-250", 2), ("POT-12", 1))
    reponse = client.post(
        "/api/v1/commandes", json={"panier_id": panier_id, "moyen": "carte", "numero_carte": CARTE}
    )
    assert reponse.status_code == 201
    commande = reponse.json()
    assert commande["statut"] == "payée"
    assert commande["total"] == 51980  # 519,80 DH, livraison offerte
    assert commande["reference_paiement"].startswith("TX-")
    assert client.get("/api/v1/produits/ARG-250").json()["stock"] == 38


def test_400_panier_vide(client):
    reponse = client.post(
        "/api/v1/commandes", json={"panier_id": nouveau_panier(client), "moyen": "livraison"}
    )
    assert reponse.status_code == 400


def test_400_carte_invalide(client):
    panier_id = nouveau_panier(client, ("ARG-250", 1))
    reponse = client.post(
        "/api/v1/commandes", json={"panier_id": panier_id, "moyen": "carte", "numero_carte": "1234"}
    )
    assert reponse.status_code == 400


def test_402_paiement_refuse_et_panier_restitue(client):
    panier_id = nouveau_panier(client, ("TAP-01", 3))  # 3 600 DH > plafond à la livraison
    reponse = client.post("/api/v1/commandes", json={"panier_id": panier_id, "moyen": "livraison"})
    assert reponse.status_code == 402
    assert client.get(f"/api/v1/paniers/{panier_id}").json()["nombre_articles"] == 3
    assert client.get("/api/v1/produits/TAP-01").json()["stock"] == 3  # stock libéré


def test_204_annuler_puis_409_apres_expedition(client):
    def commander() -> str:
        panier_id = nouveau_panier(client, ("ARG-310", 1))
        corps = {"panier_id": panier_id, "moyen": "livraison"}
        return client.post("/api/v1/commandes", json=corps).json()["numero"]

    premiere = commander()
    assert client.delete(f"/api/v1/commandes/{premiere}").status_code == 204
    assert client.get(f"/api/v1/commandes/{premiere}").json()["statut"] == "annulée"

    seconde = commander()
    assert client.post(f"/api/v1/commandes/{seconde}/expedition").status_code == 200
    assert client.delete(f"/api/v1/commandes/{seconde}").status_code == 409


def test_403_commande_d_un_autre_client(client):
    panier_id = nouveau_panier(client, ("ARG-310", 1))
    numero = client.post(
        "/api/v1/commandes", json={"panier_id": panier_id, "moyen": "virement"}
    ).json()["numero"]
    entetes_autre = {"X-Client-Email": "pirate@example.ma"}
    assert client.get(f"/api/v1/commandes/{numero}", headers=entetes_autre).status_code == 403
    entetes_proprietaire = {"X-Client-Email": "invite@example.ma"}
    assert (
        client.get(f"/api/v1/commandes/{numero}", headers=entetes_proprietaire).status_code == 200
    )


def test_une_commande_payee_declenche_l_alerte_de_stock(client):
    panier_id = nouveau_panier(client, ("ARG-500", 2))  # stock 6 → 4 < 5
    client.post(
        "/api/v1/commandes",
        json={"panier_id": panier_id, "moyen": "mobile", "telephone": "0612345678"},
    )
    alertes = client.app.state.etat.alertes.alertes
    assert [(a.sku, a.stock_restant) for a in alertes] == [("ARG-500", 4)]


# --- Assistant et interface --------------------------------------------------------------
def test_l_assistant_repond_avec_ses_sources(client):
    reponse = client.post(
        "/api/v1/assistant/questions", json={"question": "Comment utiliser un code promo ?"}
    )
    assert reponse.status_code == 200
    assert reponse.json()["sources"] == ["paiement.md › Codes promo"]


def test_l_interface_web_est_servie_a_la_racine(client):
    reponse = client.get("/")
    assert reponse.status_code == 200
    assert "SoukConnect" in reponse.text


def test_la_documentation_openapi_est_generee(client):
    assert "/api/v1/commandes" in client.get("/openapi.json").json()["paths"]