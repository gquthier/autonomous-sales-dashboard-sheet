"""Chargement de la configuration (JSON). Tout ce qui est métier passe par ici."""
from __future__ import annotations
import json
import os

DEFAULTS = {
    "outcomes": ["Signé", "Perdu", "R2", "Offre envoyée"],
    "objections": [],
    "require": {"Perdu": ["objection"], "Signé": ["amount"], "R2": ["r2_date"]},
    "outcome_needs_status": "held",
    "goals": {},
    "projector": {"target_revenue": 20000},
    "adapters": {
        "crm": {"type": "json", "path": "out/crm.json"},
        "sheet": {"type": "local", "path": "out/sheet.json"},
    },
    "state_path": "out/state.json",
    "output": {"xlsx": "out/dashboard.xlsx"},
    "segments": [],
    "closers": [],
    "currency": "€",
}


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        user = json.load(f)
    cfg = json.loads(json.dumps(DEFAULTS))
    for k, v in user.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    base = os.path.dirname(os.path.abspath(path))
    cfg["_base"] = base
    return cfg


def resolve(cfg: dict, p: str) -> str:
    """Chemin relatif au dossier de la config."""
    return p if os.path.isabs(p) else os.path.join(cfg.get("_base", "."), p)
