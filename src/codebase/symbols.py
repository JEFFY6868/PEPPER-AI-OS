"""Symbol indexing utilities for the codebase manager."""

from __future__ import annotations

from typing import Iterable, Optional

from .models import SymbolInfo


class SymbolIndex:
    """A lightweight index for looking up parsed symbols."""

    def __init__(self, symbols: Optional[Iterable[SymbolInfo]] = None) -> None:
        self._symbols: list[SymbolInfo] = list(symbols or [])

    def add(self, symbol: SymbolInfo) -> None:
        self._symbols.append(symbol)

    def find(self, name: str, kind: Optional[str] = None) -> Optional[SymbolInfo]:
        for symbol in self._symbols:
            if symbol.name == name and (kind is None or symbol.kind == kind):
                return symbol
        return None

    def find_many(self, name: str, kind: Optional[str] = None) -> list[SymbolInfo]:
        matches: list[SymbolInfo] = []
        for symbol in self._symbols:
            if symbol.name == name and (kind is None or symbol.kind == kind):
                matches.append(symbol)
        return matches

    def by_kind(self, kind: str) -> list[SymbolInfo]:
        return [symbol for symbol in self._symbols if symbol.kind == kind]

    def all(self) -> list[SymbolInfo]:
        return list(self._symbols)
