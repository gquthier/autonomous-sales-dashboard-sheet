"""Adaptateur CRM abstrait + adaptateur fichier JSON fictif pour la démo."""
from __future__ import annotations
import json
import os
from typing import Dict, List, Optional

# Champs de closing modifiables des deux côtés (feuille et CRM).
EDITABLE = ["outcome", "amount", "objection", "r2_date"]


class CRMAdapter:
    """Contrat minimal. Écrivez une sous-classe pour votre CRM (HubSpot, Pipedrive, base maison...)."""

    def list_leads(self) -> List[dict]:
        raise NotImplementedError

    def list_calls(self) -> List[dict]:
        raise NotImplementedError

    def list_ads(self) -> List[dict]:
        raise NotImplementedError

    def update_call(self, call_id: str, fields: Dict[str, object], author: Optional[str] = None) -> None:
        raise NotImplementedError


class JsonCRM(CRMAdapter):
    """CRM fictif : un fichier JSON {leads, calls, ads}."""

    def __init__(self, path: str):
        self.path = path

    def _read(self) -> dict:
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data: dict) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

    def list_leads(self):
        return self._read()["leads"]

    def list_calls(self):
        return self._read()["calls"]

    def list_ads(self):
        return self._read()["ads"]

    def update_call(self, call_id, fields, author=None):
        data = self._read()
        for c in data["calls"]:
            if c["id"] == call_id:
                c.update(fields)
                # Piège réel : une saisie venue de la feuille n'a pas de nom d'auteur côté CRM.
                c["updated_by"] = author
                c["updated_via"] = "sheet" if author is None else "crm"
                self._write(data)
                return
        raise KeyError(call_id)


def make_crm(spec: dict, resolve) -> CRMAdapter:
    t = spec.get("type", "json")
    if t == "json":
        return JsonCRM(resolve(spec["path"]))
    raise ValueError("Adaptateur CRM inconnu : %s (écrivez le vôtre, voir references/03-synchro.md)" % t)
