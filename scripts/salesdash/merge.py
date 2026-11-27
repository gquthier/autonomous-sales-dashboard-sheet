"""Fusion à 3 voies et validation des saisies de closing.

Trois valeurs par case : `base` (dernière valeur synchronisée), `sheet` (ce que la feuille affiche), `crm`.
- feuille == CRM            -> rien à faire
- feuille == base           -> le CRM a changé : on prend le CRM
- CRM == base               -> la feuille a changé : on valide puis on envoie au CRM
- les deux ont changé       -> conflit : le CRM gagne
"""
from __future__ import annotations
from datetime import date
from typing import Dict, List, Optional, Tuple

from .crm import EDITABLE


def norm(field: str, v):
    """Valeur comparable. Vide -> None. Montant -> float quand c'est possible, sinon texte brut (la validation le refusera)."""
    if v is None:
        return None
    if isinstance(v, str):
        v = v.strip()
        if v == "":
            return None
    if field == "amount":
        try:
            return float(str(v).replace(" ", "").replace(",", ".").replace("€", ""))
        except ValueError:
            return str(v)
    return v if not isinstance(v, str) else v


def validate(cand: dict, status: str, cfg: dict) -> List[str]:
    """Liste des raisons de refus (vide = saisie acceptée). `cand` = valeurs normalisées des 4 cases."""
    errs: List[str] = []
    outcome = cand.get("outcome")
    if outcome is not None:
        if outcome not in cfg["outcomes"]:
            errs.append("outcome inconnu « %s »" % outcome)
        need = cfg.get("outcome_needs_status")
        if need and status != need:
            errs.append("outcome impossible : l'appel n'est pas « %s »" % need)
        for f in cfg["require"].get(outcome, []):
            if cand.get(f) in (None, 0, 0.0):
                errs.append("« %s » sans %s" % (outcome, f))
    amt = cand.get("amount")
    if isinstance(amt, str):
        errs.append("montant illisible « %s »" % amt)
    elif isinstance(amt, float) and amt < 0:
        errs.append("montant négatif")
    obj = cand.get("objection")
    if obj is not None and cfg.get("objections") and obj not in cfg["objections"]:
        errs.append("objection inconnue « %s »" % obj)
    r2 = cand.get("r2_date")
    if r2 is not None:
        try:
            date.fromisoformat(str(r2))
        except ValueError:
            errs.append("date de R2 invalide (AAAA-MM-JJ)")
    return errs


def merge_row(base: Optional[dict], sheet: Optional[dict], crm: dict, status: str, cfg: dict) -> Tuple[dict, dict, dict, str]:
    """Retourne (valeurs affichées dans la feuille, mises à jour à envoyer au CRM, nouvelle base, message Sync)."""
    shown: Dict[str, object] = {}
    to_crm: Dict[str, object] = {}
    new_base = dict(base or {})
    conflicts: List[str] = []
    sheet_changes: Dict[str, object] = {}
    for f in EDITABLE:
        c = norm(f, crm.get(f))
        if sheet is None or base is None:  # première apparition de l'appel : le CRM fait foi
            shown[f] = c
            new_base[f] = c
            continue
        s = norm(f, sheet.get(f))
        b = norm(f, base.get(f))
        if s == c:
            shown[f] = c
            new_base[f] = c
        elif s == b:
            shown[f] = c
            new_base[f] = c
        elif c == b:
            shown[f] = s
            sheet_changes[f] = s
        else:
            shown[f] = c
            new_base[f] = c
            conflicts.append(f)
    msg = "OK"
    if sheet_changes:
        cand = {f: norm(f, shown[f]) for f in EDITABLE}
        errs = validate(cand, status, cfg)
        if errs:
            msg = "Refusé : " + " ; ".join(errs)   # la case reste telle que saisie, le CRM n'est pas touché
        else:
            to_crm = dict(sheet_changes)
            for f, v in sheet_changes.items():
                new_base[f] = v
            msg = "Envoyé au CRM (%s)" % ", ".join(sheet_changes)
    if conflicts:
        msg += " · conflit sur %s : CRM retenu" % ", ".join(conflicts)
    return shown, to_crm, new_base, msg
