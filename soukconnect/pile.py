"""Pile (LIFO) : le dernier élément empilé est le premier dépilé."""

from __future__ import annotations


class PileVide(Exception):  # noqa: N818
    """On a demandé le sommet d'une pile vide."""


class Pile[T]:
    """Pile d'éléments de type T, adossée à une liste : empiler et dépiler coûtent O(1)."""

    def __init__(self) -> None:
        self._elements: list[T] = []

    def empiler(self, element: T) -> None:
        self._elements.append(element)

    def depiler(self) -> T:
        if not self._elements:
            raise PileVide("La pile est vide")
        return self._elements.pop()  # pop() sans argument : retire le DERNIER, O(1)

    def sommet(self) -> T:
        if not self._elements:
            raise PileVide("La pile est vide")
        return self._elements[-1]

    def est_vide(self) -> bool:
        return not self._elements

    def vider(self) -> None:
        self._elements.clear()

    def __len__(self) -> int:
        return len(self._elements)
