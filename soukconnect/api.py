"""API REST de SoukConnect (FastAPI). Lancer : uvicorn soukconnect.api:app --reload"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from soukconnect.catalogue import ProduitIntrouvable
from soukconnect.categories import Categorie
from soukconnect.client import Client
from soukconnect.depots import RessourceIntrouvable
from soukconnect.donnees_demo import Etat, creer_etat_demo
from soukconnect.exceptions import (
    ErreurSoukConnect,
    PaiementRefuse,
    PanierVideError,
    StockInsuffisantError,
    TransitionInterdite,
)
from soukconnect.schemas import (
    CategorieDto,
    CommandeDto,
    CommandeIn,
    LigneIn,
    PanierDto,
    PanierIn,
    ProduitDto,
    QuestionIn,
    ReponseDto,
)

DOSSIER_WEB = Path(__file__).resolve().parent.parent / "web"

# Chaque exception mÃ©tier correspond Ã  un code HTTP prÃ©cis.
CODES_HTTP: dict[type[Exception], int] = {
    ErreurSoukConnect: 400,  # par dÃ©faut : requÃªte invalide
    ValueError: 400,  # carte ou tÃ©lÃ©phone mal saisis, moyen inconnuâ€¦
    KeyError: 404,  # produit absent du panier
    PanierVideError: 400,
    PaiementRefuse: 402,  # Payment Required
    ProduitIntrouvable: 404,
    RessourceIntrouvable: 404,
    StockInsuffisantError: 409,  # Conflict
    TransitionInterdite: 409,
}


def obtenir_etat(request: Request) -> Etat:
    """Injection de dÃ©pendances : chaque route reÃ§oit l'Ã©tat sans le crÃ©er elle-mÃªme."""
    return request.app.state.etat


EtatInjecte = Annotated[Etat, Depends(obtenir_etat)]
routeur = APIRouter(prefix="/api/v1")


# --- Catalogue ---------------------------------------------------------------------------
@routeur.get("/produits", response_model=list[ProduitDto], tags=["catalogue"])
def lister_produits(
    etat: EtatInjecte,
    q: str | None = None,
    categorie: str | None = None,
    prix_min: Annotated[int | None, Query(alias="prixMin", ge=0)] = None,
    prix_max: Annotated[int | None, Query(alias="prixMax", ge=0)] = None,
):
    """Filtres facultatifs ; prixMin et prixMax en centimes (30000 = 300 DH)."""
    produits = etat.catalogue.rechercher(
        texte=q,
        categorie=categorie,
        prix_min=Decimal(prix_min) / 100 if prix_min is not None else None,
        prix_max=Decimal(prix_max) / 100 if prix_max is not None else None,
    )
    return [ProduitDto.depuis(p, etat.catalogue.categorie_de(p)) for p in produits]


@routeur.get("/produits/{sku}", response_model=ProduitDto, tags=["catalogue"])
def detail_produit(sku: str, etat: EtatInjecte):
    produit = etat.catalogue.catalogue.trouver(sku)  # ProduitIntrouvable â†’ 404
    return ProduitDto.depuis(produit, etat.catalogue.categorie_de(produit))


def _arbre(categorie: Categorie) -> CategorieDto:
    return CategorieDto(
        nom=categorie.nom,
        nombre_produits=categorie.nombre_produits(),
        enfants=[_arbre(enfant) for enfant in categorie.enfants],
    )


@routeur.get("/categories", response_model=CategorieDto, tags=["catalogue"])
def arbre_des_categories(etat: EtatInjecte):
    return _arbre(etat.catalogue.categories)


# --- Panier ------------------------------------------------------------------------------
@routeur.post("/paniers", response_model=PanierDto, status_code=201, tags=["panier"])
def creer_panier(etat: EtatInjecte, corps: PanierIn | None = None):
    corps = corps or PanierIn()
    identifiant, panier = etat.paniers.creer(Client(corps.nom, corps.email, corps.ville))
    return PanierDto.depuis(identifiant, panier)


@routeur.get("/paniers/{panier_id}", response_model=PanierDto, tags=["panier"])
def voir_panier(panier_id: str, etat: EtatInjecte):
    return PanierDto.depuis(panier_id, etat.paniers.obtenir(panier_id))


@routeur.post("/paniers/{panier_id}/lignes", response_model=PanierDto, tags=["panier"])
def ajouter_au_panier(panier_id: str, ligne: LigneIn, etat: EtatInjecte):
    panier = etat.paniers.obtenir(panier_id)
    panier.ajouter(etat.catalogue.catalogue.trouver(ligne.sku), ligne.quantite)
    return PanierDto.depuis(panier_id, panier)


@routeur.delete("/paniers/{panier_id}/lignes/{sku}", response_model=PanierDto, tags=["panier"])
def retirer_du_panier(panier_id: str, sku: str, etat: EtatInjecte):
    panier = etat.paniers.obtenir(panier_id)
    panier.retirer(etat.catalogue.catalogue.trouver(sku))
    return PanierDto.depuis(panier_id, panier)


# --- Commandes ---------------------------------------------------------------------------
@routeur.post("/commandes", response_model=CommandeDto, status_code=201, tags=["commandes"])
def passer_commande(corps: CommandeIn, etat: EtatInjecte):
    panier = etat.paniers.obtenir(corps.panier_id)
    details = {"numero_carte": corps.numero_carte or "", "telephone": corps.telephone or ""}
    moyen = etat.paiements.creer(corps.moyen, details)  # Factory
    commande = etat.service_commande.passer_commande(panier, moyen)  # Facade
    return CommandeDto.depuis(commande)


@routeur.get("/commandes/{numero}", response_model=CommandeDto, tags=["commandes"])
def detail_commande(
    numero: str,
    etat: EtatInjecte,
    email_client: Annotated[str | None, Header(alias="X-Client-Email")] = None,
):
    commande = etat.commandes.obtenir(numero)
    # ContrÃ´le d'accÃ¨s simplifiÃ© : en production, l'identitÃ© vient d'un jeton (chapitre 09)
    if email_client is not None and email_client.lower() != commande.client.email:
        raise HTTPException(status_code=403, detail="AccÃ¨s refusÃ©")
    return CommandeDto.depuis(commande)

@routeur.post(
    "/commandes/{numero}/expedition",
    response_model=CommandeDto,
    tags=["commandes"],
)
def expedier_commande(numero: str, etat: EtatInjecte):
    commande = etat.service_commande.expedier(numero)
    return CommandeDto.depuis(commande)


@routeur.delete(
    "/commandes/{numero}",
    status_code=204,
    tags=["commandes"],
)
def annuler_commande(numero: str, etat: EtatInjecte):
    etat.service_commande.annuler(numero)
    return Response(status_code=204)
# Ã€ vous : deux routes du back-office, sur le modÃ¨le des prÃ©cÃ©dentes
#   POST   /commandes/{numero}/expedition  â†’ 200 et la commande ; 409 si elle n'est pas payÃ©e
#   DELETE /commandes/{numero}             â†’ 204 sans corps ; 409 si elle est dÃ©jÃ  expÃ©diÃ©e
# Elles dÃ©lÃ¨guent Ã  etat.service_commande (expedier, annuler) : aucune rÃ¨gle mÃ©tier ici.


# --- Assistant IA ------------------------------------------------------------------------
@routeur.post("/assistant/questions", response_model=ReponseDto, tags=["assistant"])
def poser_question(corps: QuestionIn, etat: EtatInjecte):
    reponse = etat.assistant.repondre(corps.question)
    return ReponseDto(reponse=reponse.texte, sources=reponse.sources, score=reponse.score)


# --- Assemblage de l'application ---------------------------------------------------------
def _gestionnaire(code: int):
    async def gerer(request: Request, erreur: Exception) -> JSONResponse:
        message = erreur.args[0] if erreur.args else str(erreur)
        return JSONResponse(status_code=code, content={"detail": str(message)})

    return gerer


def creer_app(etat: Etat | None = None) -> FastAPI:
    """Fabrique d'application : chaque test peut partir d'un Ã©tat neuf."""
    app = FastAPI(
        title="API SoukConnect",
        version="1.0.0",
        description="Catalogue, panier, commandes et assistant client des coopÃ©ratives.",
    )
    app.state.etat = etat or creer_etat_demo()
    for type_erreur, code in CODES_HTTP.items():
        app.add_exception_handler(type_erreur, _gestionnaire(code))
    app.include_router(routeur)
    if DOSSIER_WEB.is_dir():  # l'interface web est servie Ã  la racine : http://127.0.0.1:8000/
        app.mount("/", StaticFiles(directory=DOSSIER_WEB, html=True), name="web")
    return app


app = creer_app()