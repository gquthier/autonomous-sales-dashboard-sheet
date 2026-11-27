"""Passage de synchro : CRM <-> onglet Closing, puis calcul des indicateurs. À lancer toutes les 5 minutes (cron, Railway, launchd)."""
from __future__ import annotations
import json
import os
from typing import Dict

from .crm import EDITABLE
from .merge import merge_row, norm
from .store import SheetStore
from .crm import CRMAdapter


def load_state(path: str) -> dict:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_state(path: str, state: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)


def closing_row(call: dict, lead: dict, shown: dict, msg: str) -> dict:
    row = {
        "date": call["date"], "prospect": lead.get("name", call["lead_id"]), "segment": lead.get("segment", ""),
        "closer": call.get("closer", ""), "status": call["status"], "lead_id": call["lead_id"],
    }
    row.update({f: shown.get(f) for f in EDITABLE})
    row["sync"] = msg
    return row


def run_sync(crm: CRMAdapter, store: SheetStore, cfg: dict, state_path: str, dry_run: bool = False, author=None) -> dict:
    """Retourne un rapport {rows, pushed, refused, conflicts}. En dry_run, rien n'est écrit (ni CRM, ni feuille, ni état)."""
    leads = {l["id"]: l for l in crm.list_leads()}
    calls = crm.list_calls()
    sheet_rows = store.read_closing()
    state = load_state(state_path)
    out_rows: Dict[str, dict] = {}
    pushed, refused, conflicts = [], [], []
    for call in sorted(calls, key=lambda c: (c["date"], c["id"])):
        cid = call["id"]
        base = state.get(cid)
        sheet = sheet_rows.get(cid)
        shown, to_crm, new_base, msg = merge_row(base, sheet, call, call["status"], cfg)
        if to_crm:
            pushed.append((cid, to_crm))
            if not dry_run:
                crm.update_call(cid, to_crm, author=author)
        if msg.startswith("Refusé"):
            refused.append((cid, msg))
        if "conflit" in msg:
            conflicts.append((cid, msg))
        out_rows[cid] = closing_row(call, leads.get(call["lead_id"], {}), shown, msg)
        state[cid] = {f: norm(f, new_base.get(f)) for f in EDITABLE}
    if not dry_run:
        store.write_closing(out_rows)
        save_state(state_path, state)
    return {"rows": out_rows, "pushed": pushed, "refused": refused, "conflicts": conflicts}
