"""Stockage de la feuille côté onglet Closing : lecture et écriture des lignes.
LocalSheet = fichier JSON modifiable à la main (démo et tests). GoogleSheetStore est dans gsheets.py."""
from __future__ import annotations
import json
import os
from typing import Dict


class SheetStore:
    def read_closing(self) -> Dict[str, dict]:
        raise NotImplementedError

    def write_closing(self, rows: Dict[str, dict]) -> None:
        raise NotImplementedError


class LocalSheet(SheetStore):
    def __init__(self, path: str):
        self.path = path

    def read_closing(self):
        if not os.path.exists(self.path):
            return {}
        with open(self.path, encoding="utf-8") as f:
            return json.load(f).get("closing", {})

    def write_closing(self, rows):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"closing": rows}, f, ensure_ascii=False, indent=1)


def make_store(spec: dict, resolve) -> SheetStore:
    t = spec.get("type", "local")
    if t == "local":
        return LocalSheet(resolve(spec["path"]))
    if t == "google":
        from .gsheets import GoogleSheetStore
        return GoogleSheetStore(spec)
    raise ValueError("Store inconnu : %s" % t)
