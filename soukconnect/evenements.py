"""Bus d'événements minimal : le pattern Observer."""

from collections.abc import Callable
from typing import Any

Abonne = Callable[[Any], None]


class Evenements:
    def __init__(self) -> None:
        self._abonnes: dict[str, list[Abonne]] = {}

    def abonner(self, nom: str, fonction: Abonne) -> None:
        self._abonnes.setdefault(nom, []).append(fonction)

    def publier(self, nom: str, donnee: Any) -> None:
        """L'émetteur ne connaît pas ses abonnés : il publie, chacun réagit."""
        for fonction in self._abonnes.get(nom, []):
            fonction(donnee)
