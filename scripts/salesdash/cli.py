"""Ligne de commande : demo | sync | build.  `python3 -m salesdash.cli demo` fonctionne sans aucune clé."""
from __future__ import annotations
import argparse
import json
import os
import sys
from datetime import date

from . import config as C
from .crm import make_crm
from .demo import generate, SEGMENTS, CLOSERS, OBJECTIONS
from .store import make_store
from .sync import run_sync


try:
    from . import xlsx
except ImportError:  # openpyxl absent
    xlsx = None


def _load(cfg_path):
    cfg = C.load(cfg_path)
    res = lambda p: C.resolve(cfg, p)
    return cfg, res


def cmd_demo(a):
    cfg, res = _load(a.config)
    generate(res(cfg["adapters"]["crm"]["path"]))
    for p in (cfg["adapters"]["sheet"]["path"], cfg["state_path"]):
        if os.path.exists(res(p)):
            os.remove(res(p))
    print("CRM fictif écrit :", res(cfg["adapters"]["crm"]["path"]))
    cmd_sync(argparse.Namespace(config=a.config, dry_run=False, period="month", segment=None, ref=None))


def cmd_sync(a):
    cfg, res = _load(a.config)
    crm = make_crm(cfg["adapters"]["crm"], res)
    store = make_store(cfg["adapters"]["sheet"], res)
    rep = run_sync(crm, store, cfg, res(cfg["state_path"]), dry_run=a.dry_run)
    print("lignes: %d · envoyées au CRM: %d · refusées: %d · conflits: %d" % (len(rep["rows"]), len(rep["pushed"]), len(rep["refused"]), len(rep["conflicts"])))
    for cid, msg in rep["refused"]:
        print("  refusé", cid, "->", msg)
    ref = date.fromisoformat(a.ref) if a.ref else None
    out = res(cfg["output"]["xlsx"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    # Les indicateurs sont calculés sur l'état du CRM APRÈS fusion (en dry-run : CRM + saisies valides appliquées à blanc).
    calls = crm.list_calls()
    if a.dry_run:
        by = {c["id"]: dict(c) for c in calls}
        for cid, upd in rep["pushed"]:
            by[cid].update(upd)
        calls = list(by.values())
    try:
        if xlsx is None:
            raise ImportError
        xlsx.build(out, crm.list_leads(), calls, crm.list_ads(), rep["rows"], cfg, period=a.period, ref=ref, segment=a.segment)
        print("xlsx :", out)
    except ImportError:  # openpyxl absent : repli en JSON local (pip install openpyxl pour le .xlsx)
        out = out.rsplit(".", 1)[0] + ".json"
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"closing": rep["rows"]}, f, ensure_ascii=False, indent=1)
        print("openpyxl absent, JSON écrit :", out)


def main(argv=None):
    p = argparse.ArgumentParser(prog="salesdash")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("demo", cmd_demo), ("sync", cmd_sync)):
        s = sub.add_parser(name)
        s.add_argument("--config", default="template/config.example.json")
        if name == "sync":
            s.add_argument("--dry-run", action="store_true", help="ne rien écrire (CRM, feuille, état) ; produit seulement le .xlsx")
            s.add_argument("--period", choices=["week", "month"], default="month")
            s.add_argument("--segment", default=None)
            s.add_argument("--ref", default=None, help="date de référence AAAA-MM-JJ")
        s.set_defaults(fn=fn)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
