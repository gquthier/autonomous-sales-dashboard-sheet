"""Tests à blanc, sans clé : python3 -m unittest discover -s tests -v"""
import json
import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from salesdash import config as C, metrics as M, xlsx
from salesdash.crm import JsonCRM
from salesdash.demo import generate
from salesdash.formulas import to_locale
from salesdash.merge import merge_row, validate
from salesdash.store import LocalSheet
from salesdash.sync import run_sync

CFG_PATH = os.path.join(os.path.dirname(__file__), "..", "template", "config.example.json")


def cfg():
    return C.load(CFG_PATH)


class Merge(unittest.TestCase):
    def test_three_way(self):
        c = cfg()
        base = {"outcome": None, "amount": None, "objection": None, "r2_date": None}
        # la feuille change, le CRM non -> envoyé
        shown, to_crm, nb, msg = merge_row(base, {**base, "outcome": "Perdu", "objection": "Prix"}, dict(base), "held", c)
        self.assertEqual(to_crm, {"outcome": "Perdu", "objection": "Prix"}); self.assertTrue(msg.startswith("Envoyé"))
        # le CRM change, la feuille non -> repris
        shown, to_crm, nb, msg = merge_row(base, dict(base), {**base, "outcome": "R2", "r2_date": "2026-11-30"}, "held", c)
        self.assertEqual((shown["outcome"], to_crm), ("R2", {}))
        # conflit : le CRM gagne
        shown, to_crm, nb, msg = merge_row(base, {**base, "amount": "500"}, {**base, "amount": 400.0}, "held", c)
        self.assertEqual(shown["amount"], 400.0); self.assertIn("conflit", msg); self.assertEqual(to_crm, {})

    def test_incomplete_refused(self):
        c = cfg()
        base = {"outcome": None, "amount": None, "objection": None, "r2_date": None}
        shown, to_crm, nb, msg = merge_row(base, {**base, "outcome": "Perdu"}, dict(base), "held", c)
        self.assertEqual(to_crm, {}); self.assertTrue(msg.startswith("Refusé")); self.assertIn("objection", msg)
        self.assertIsNone(nb["outcome"])  # la base n'avance pas

    def test_validate_rules(self):
        c = cfg()
        self.assertTrue(validate({"outcome": "Signé", "amount": None}, "held", c))
        self.assertTrue(validate({"outcome": "Signé", "amount": 300.0}, "no_show", c))
        self.assertEqual(validate({"outcome": "Signé", "amount": 300.0}, "held", c), [])
        self.assertTrue(validate({"outcome": "R2", "r2_date": "demain"}, "held", c))


class Metrics(unittest.TestCase):
    def test_noshow_per_prospect_and_auto(self):
        leads = [{"id": "a", "created": "2026-11-02", "segment": "S", "source": "pub", "booked_by": "self", "qualified": True},
                 {"id": "b", "created": "2026-11-02", "segment": "S", "source": "pub", "booked_by": "team", "qualified": False}]
        calls = [{"id": "1", "lead_id": "a", "date": "2026-11-03", "status": "no_show"},
                 {"id": "2", "lead_id": "a", "date": "2026-11-05", "status": "held", "outcome": "Signé", "amount": 100.0},
                 {"id": "3", "lead_id": "b", "date": "2026-11-03", "status": "no_show"}]
        m = M.compute(leads, calls, [], date(2026, 11, 1), date(2026, 12, 1))
        self.assertEqual((m["shown"], m["noshow"]), (1, 1))      # a est venu : pas un absent
        self.assertEqual(m["noshow_pct"], 0.5)
        self.assertEqual(m["auto"], 1)
        self.assertEqual(m["revenue"], 100.0)

    def test_projector(self):
        steps = dict(M.projector(10000, {"avg_basket": 500, "close_pct": .25, "show_pct": .8, "book_pct": .5, "cpl": 10}))
        self.assertEqual(steps["Ventes"], 20); self.assertEqual(steps["Appels tenus"], 80); self.assertEqual(steps["Budget pub"], 2000)


class Formulas(unittest.TestCase):
    def test_locale(self):
        self.assertEqual(to_locale('=SUMIFS(A:A,B:B,">0,5")'), '=SUMIFS(A:A;B:B;">0,5")')
        self.assertEqual(to_locale("=IFERROR(A1/B1*1.5,0)"), "=IFERROR(A1/B1*1,5;0)")
        self.assertEqual(to_locale("=COUNTIF('Mes, Données'!A:A,1)"), "=COUNTIF('Mes, Données'!A:A;1)")
        self.assertEqual(to_locale("=SUM(A1,A2)", comma_locale=False), "=SUM(A1,A2)")


class EndToEnd(unittest.TestCase):
    def test_two_ways(self):
        with tempfile.TemporaryDirectory() as d:
            crm_p, sheet_p, st = (os.path.join(d, n) for n in ("crm.json", "sheet.json", "state.json"))
            generate(crm_p)
            crm, sheet, c = JsonCRM(crm_p), LocalSheet(sheet_p), cfg()
            r = run_sync(crm, sheet, c, st)
            self.assertEqual(len(r["rows"]), len(crm.list_calls()))
            held = [i for i, x in r["rows"].items() if x["status"] == "held" and x["outcome"] is None]
            # sens feuille -> CRM : saisie valide
            rows = sheet.read_closing()
            rows[held[0]].update(outcome="Signé", amount="450")
            # saisie incomplète : refusée
            rows[held[1]].update(outcome="Perdu")
            sheet.write_closing(rows)
            r = run_sync(crm, sheet, c, st)
            got = {x["id"]: x for x in crm.list_calls()}
            self.assertEqual((got[held[0]]["outcome"], got[held[0]]["amount"]), ("Signé", 450.0))
            self.assertIsNone(got[held[0]]["updated_by"]); self.assertEqual(got[held[0]]["updated_via"], "sheet")
            self.assertIsNone(got[held[1]]["outcome"])
            self.assertTrue(sheet.read_closing()[held[1]]["sync"].startswith("Refusé"))
            # sens CRM -> feuille
            crm.update_call(held[2], {"outcome": "R2", "r2_date": "2026-11-30"}, author="closer-a")
            run_sync(crm, sheet, c, st)
            self.assertEqual(sheet.read_closing()[held[2]]["outcome"], "R2")
            # la saisie refusée corrigée passe au tour suivant
            rows = sheet.read_closing(); rows[held[1]]["objection"] = "Prix"; sheet.write_closing(rows)
            run_sync(crm, sheet, c, st)
            self.assertEqual({x["id"]: x for x in crm.list_calls()}[held[1]]["outcome"], "Perdu")
            # dry-run : rien n'est écrit
            rows = sheet.read_closing(); rows[held[3]].update(outcome="Perdu", objection="Temps"); sheet.write_closing(rows)
            r = run_sync(crm, sheet, c, st, dry_run=True)
            self.assertEqual(len(r["pushed"]), 1)
            self.assertIsNone({x["id"]: x for x in crm.list_calls()}[held[3]]["outcome"])

    def test_xlsx(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "crm.json"); data = generate(p)
            out = xlsx.build(os.path.join(d, "o.xlsx"), data["leads"], data["calls"], data["ads"], {}, cfg())
            import openpyxl
            wb = openpyxl.load_workbook(out)
            self.assertEqual(wb.sheetnames, ["Dashboard", "Hebdo", "Mensuel", "Jour", "Segments", "Campagnes", "Closing", "Closers", "Leads", "Objectifs"])
            self.assertEqual(len(wb["Dashboard"]._charts), 6)


if __name__ == "__main__":
    unittest.main()
