"""Rendu .xlsx local (openpyxl) : mode --dry-run et contrôle visuel sans toucher à Google.
Règle apprise à la dure : les graphiques sont créés APRÈS l'écriture des valeurs (sur des plages vides, ils perdent couleurs et types)."""
from __future__ import annotations
from datetime import date, timedelta
from typing import Dict, List, Optional

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL
from openpyxl.worksheet.datavalidation import DataValidation

from . import metrics as M

NAVY, BLUE, SUB, BAND, TOTAL, INPUT = "0B1F3A", "1C4587", "DCE6F5", "F4F7FB", "E8EEF8", "FFF7D6"
FAM_COLORS = {"Pub": "1C4587", "Leads": "2B6CB0", "Booking": "2BA3A3", "Présence": "3A8D6E", "Agenda": "5B7083",
              "Closing": "7A5AF8", "Finance": "0B7A3B", "Sources": "8E9AAF"}
STATUS_FILL = {"good": ("D7F2E3", "0B7A3B"), "mid": ("FFF1CC", "8A5A00"), "bad": ("FBE0E0", "B42318"), "none": ("F4F7FB", "1F2937")}
SERIES = ["1C4587", "2BA3A3", "F2A900", "E4572E", "7A5AF8", "8E9AAF"]
STATUS_FR = {"held": "Tenu", "no_show": "Pas venu", "canceled": "Annulé", "rescheduled": "Reporté", "scheduled": "Prévu"}
thin = Side(style="thin", color="E5E7EB")
BORDER = Border(top=thin, bottom=thin, left=thin, right=thin)


def fill(c):
    return PatternFill("solid", start_color=c, end_color=c)


def numfmt(kind: str, cur: str) -> str:
    return {"cur": '#,##0 "%s";-#,##0 "%s";"–"' % (cur, cur), "cur2": '#,##0.00 "%s";-#,##0.00 "%s";"–"' % (cur, cur),
            "int": '#,##0;-#,##0;"–"', "pct": '0.0%;-0.0%;"–"', "x": '0.00"x";-0.00"x";"–"'}[kind]


def title(ws, text, width):
    ws["A1"] = text
    ws["A1"].font = Font(name="Arial", size=14, bold=True, color="FFFFFF")
    for c in range(1, width + 1):
        ws.cell(1, c).fill = fill(NAVY)
    ws.row_dimensions[1].height = 26
    ws.sheet_view.showGridLines = False


def metric_table(ws, ttl: str, rows: List[tuple], total: Optional[dict], cur: str, label_header: str = "Période") -> Dict[str, int]:
    """Lignes = (étiquette, dict d'indicateurs). Familles repliables. Retourne {clé: n° de colonne}."""
    title(ws, ttl, 1 + len(M.METRICS))
    colmap: Dict[str, int] = {}
    ws.cell(3, 1, label_header)
    c = 2
    for fam in M.FAMILIES:
        keys = [m for m in M.METRICS if m[2] == fam]
        c0 = c
        for m in keys:
            colmap[m[0]] = c
            h = ws.cell(3, c, m[1])
            h.fill = fill(FAM_COLORS[fam]); h.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
            h.alignment = Alignment(horizontal="center", wrap_text=True)
            ws.column_dimensions[CL(c)].width = 13
            c += 1
        g = ws.cell(2, c0, fam)  # fusion à partir de la colonne B : jamais à cheval sur la colonne figée
        ws.merge_cells(start_row=2, start_column=c0, end_row=2, end_column=c - 1)
        g.alignment = Alignment(horizontal="center"); g.font = Font(name="Arial", bold=True, color="FFFFFF")
        for cc in range(c0, c):
            ws.cell(2, cc).fill = fill(FAM_COLORS[fam])
        ws.column_dimensions.group(CL(c0), CL(c - 1), outline_level=1, hidden=False)
    h = ws.cell(3, 1); h.fill = fill(NAVY); h.font = Font(name="Arial", bold=True, color="FFFFFF")
    ws.cell(2, 1).fill = fill(NAVY)
    ws.column_dimensions["A"].width = 24
    ws.sheet_properties.outlinePr.summaryRight = False
    r = 4
    for i, (label, m) in enumerate(rows):
        _row(ws, r, label, m, colmap, cur, BAND if i % 2 else "FFFFFF", False)
        r += 1
    if total is not None:
        _row(ws, r, "Total", total, colmap, cur, TOTAL, True)
    ws.freeze_panes = "B4"
    return colmap


def _row(ws, r, label, m, colmap, cur, bg, bold):
    a = ws.cell(r, 1, label); a.fill = fill(bg); a.font = Font(name="Arial", bold=bold, size=10)
    for key, col in colmap.items():
        c = ws.cell(r, col, m.get(key))
        c.number_format = numfmt(M.INFO[key][3], cur)
        c.fill = fill(bg); c.font = Font(name="Arial", bold=bold, size=10); c.border = BORDER


def make_period(data, kind, lo, hi, cur, ws, name, segment=None):
    leads, calls, ads = data
    rows = [(lab, M.compute(leads, calls, ads, a, b, segment)) for lab, a, b in M.buckets(kind, lo, hi)]
    tot = M.compute(leads, calls, ads, lo, hi + timedelta(days=1), segment)
    cm = metric_table(ws, name, rows, tot, cur)
    return cm, len(rows)


def dashboard_range(period: str, ref: date, custom=None):
    if period == "week":
        s = M.monday(ref); return s, s + timedelta(days=7)
    if period == "custom" and custom:
        return custom
    s = M.month_start(ref); return s, M.next_month(s)


def build(path: str, leads: list, calls: list, ads: list, closing_rows: Dict[str, dict], cfg: dict,
          period: str = "month", ref: Optional[date] = None, segment: Optional[str] = None, custom=None) -> str:
    cur = cfg.get("currency", "€")
    data = (leads, calls, ads)
    all_dates = [date.fromisoformat(x["created"]) for x in leads] + [date.fromisoformat(x["date"]) for x in calls] + [date.fromisoformat(x["date"]) for x in ads]
    lo, hi = min(all_dates), max(all_dates)
    ref = ref or hi
    wb = Workbook()
    dash = wb.active; dash.title = "Dashboard"
    heb, men, jour = wb.create_sheet("Hebdo"), wb.create_sheet("Mensuel"), wb.create_sheet("Jour")
    seg_ws, camp, clo, cls, lds, obj = (wb.create_sheet(n) for n in ["Segments", "Campagnes", "Closing", "Closers", "Leads", "Objectifs"])

    hcm, hn = make_period(data, "week", lo, hi, cur, heb, "Hebdomadaire", segment)
    make_period(data, "month", lo, hi, cur, men, "Mensuel", segment)
    make_period(data, "day", max(lo, hi - timedelta(days=29)), hi, cur, jour, "30 derniers jours", segment)

    segs = cfg.get("segments") or sorted({l["segment"] for l in leads})
    srows = M.by_segment(leads, calls, ads, lo, hi + timedelta(days=1), segs)
    scm = metric_table(seg_ws, "Segments", srows, M.compute(leads, calls, ads, lo, hi + timedelta(days=1)), cur, "Segment")

    _campagnes(camp, data, lo, hi, cur)
    _closing(clo, closing_rows, cfg)
    _closers(cls, calls, lo, hi, cfg, cur)
    _leads(lds, leads, calls, cur)
    s, e = dashboard_range(period, ref, custom)
    cur_m = M.compute(leads, calls, ads, s, e, segment)
    ps, pe = M.previous_period(s, e)
    prev_m = M.compute(leads, calls, ads, ps, pe, segment)
    _objectifs(obj, cfg, cur_m, cur)
    _dashboard(dash, cur_m, prev_m, cfg, period, s, e, segment, cur)
    _charts(dash, heb, hcm, hn, seg_ws, scm, len(srows))   # en dernier : les plages sont remplies
    wb.save(path)
    return path


def _campagnes(ws, data, lo, hi, cur):
    leads, calls, ads = data
    title(ws, "Campagnes · ad sets · pubs", 8)
    heads = [("Niveau", None), ("Dépense", "cur"), ("Leads", "int"), ("CPL", "cur2"), ("Bookés", "int"), ("Signés", "int"), ("CA signé", "cur"), ("ROAS", "x")]
    keys = ["spend", "leads", "cpl", "booked", "signed", "revenue", "roas"]
    for i, (h, f) in enumerate(heads, 1):
        c = ws.cell(3, i, h); c.fill = fill(NAVY); c.font = Font(name="Arial", bold=True, color="FFFFFF")
    ws.column_dimensions["A"].width = 44
    for i in range(2, 9):
        ws.column_dimensions[CL(i)].width = 13
    ws.sheet_properties.outlinePr.summaryBelow = False
    tree = {}
    for a in ads:
        tree.setdefault(a["campaign"], {}).setdefault(a["adset"], set()).add(a["ad"])
    r = 4

    def node(label, level, pred_l, pred_a):
        nonlocal r
        L = [l for l in leads if pred_l(l)]
        ids = {l["id"] for l in L}
        m = M.compute(L, [c for c in calls if c["lead_id"] in ids], [a for a in ads if pred_a(a)], lo, hi + timedelta(days=1))
        c0 = ws.cell(r, 1, ("    " * level) + label)
        bg = [TOTAL, BAND, "FFFFFF"][level]
        c0.fill = fill(bg); c0.font = Font(name="Arial", bold=(level == 0))
        for j, k in enumerate(keys, 2):
            c = ws.cell(r, j, m[k]); c.number_format = numfmt(M.INFO[k][3], cur); c.fill = fill(bg); c.border = BORDER
        ws.row_dimensions[r].outlineLevel = level
        r += 1

    for camp_name, adsets in sorted(tree.items()):
        node(camp_name, 0, lambda l, cn=camp_name: l["campaign"] == cn, lambda a, cn=camp_name: a["campaign"] == cn)
        for adset, ad_names in sorted(adsets.items()):
            node(adset, 1, lambda l, s=adset: l["adset"] == s, lambda a, s=adset: a["adset"] == s)
            for ad in sorted(ad_names):
                node(ad, 2, lambda l, s=adset, d=ad: l["adset"] == s and l["ad"] == d, lambda a, s=adset, d=ad: a["adset"] == s and a["ad"] == d)
    ws.freeze_panes = "B4"


def _closing(ws, rows, cfg):
    heads = ["Date", "Prospect", "Segment", "Closer", "Statut", "Outcome", "Montant", "Objection", "Date R2", "Sync"]
    title(ws, "Closing · tous les appels", len(heads))
    for i, h in enumerate(heads, 1):
        c = ws.cell(3, i, h); c.fill = fill(NAVY if i < 6 or i == 10 else "B7791F"); c.font = Font(name="Arial", bold=True, color="FFFFFF")
        ws.column_dimensions[CL(i)].width = [12, 16, 14, 11, 11, 15, 11, 16, 12, 60][i - 1]
    data = sorted(rows.values(), key=lambda x: x["date"], reverse=True)
    for r, x in enumerate(data, 4):
        vals = [x["date"], x["prospect"], x["segment"], x["closer"], STATUS_FR.get(x["status"], x["status"]),
                x.get("outcome"), x.get("amount"), x.get("objection"), x.get("r2_date"), x.get("sync")]
        for i, v in enumerate(vals, 1):
            c = ws.cell(r, i, v); c.border = BORDER
            c.fill = fill(INPUT if 6 <= i <= 9 else (BAND if r % 2 else "FFFFFF"))
        ws.cell(r, 7).number_format = '#,##0 "%s"' % cfg.get("currency", "€")
    last = 3 + max(len(data), 1)
    dv1 = DataValidation(type="list", formula1='"%s"' % ",".join(cfg["outcomes"]), allow_blank=True)
    ws.add_data_validation(dv1); dv1.add("F4:F%d" % (last + 500))
    if cfg.get("objections"):
        dv2 = DataValidation(type="list", formula1='"%s"' % ",".join(cfg["objections"]), allow_blank=True)
        ws.add_data_validation(dv2); dv2.add("H4:H%d" % (last + 500))
    ws.conditional_formatting.add("J4:J%d" % (last + 500), FormulaRule(formula=['LEFT($J4,6)="Refusé"'], font=Font(color="B42318", bold=True), fill=fill("FBE0E0")))
    ws.auto_filter.ref = "A3:J%d" % last   # trier = vue filtrée dans Google ; un tri direct est annulé par la synchro
    ws.freeze_panes = "C4"


def _closers(ws, calls, lo, hi, cfg, cur):
    closers = cfg.get("closers") or sorted({c["closer"] for c in calls if c.get("closer")})
    heads = [("Closer", None), ("Appels", "int"), ("Tenus", "int"), ("% show", "pct"), ("Offres", "int"), ("Signés", "int"), ("Close %", "pct"),
             ("R2", "int"), ("CA signé", "cur"), ("Panier moyen", "cur"), ("Objection n°1", None)]
    keys = ["calls", "held", "show_pct", "offers", "signed", "close_pct", "r2", "revenue", "avg_basket", "top_objection"]
    title(ws, "Closers", len(heads))
    for i, (h, f) in enumerate(heads, 1):
        c = ws.cell(3, i, h); c.fill = fill(NAVY); c.font = Font(name="Arial", bold=True, color="FFFFFF"); ws.column_dimensions[CL(i)].width = 15
    for r, (name, s) in enumerate(M.by_closer(calls, lo, hi + timedelta(days=1), closers), 4):
        ws.cell(r, 1, name)
        for j, k in enumerate(keys, 2):
            c = ws.cell(r, j, s[k]); c.border = BORDER
            f = heads[j - 1][1]
            if f:
                c.number_format = numfmt(f, cur)
        for j in range(1, len(heads) + 1):
            ws.cell(r, j).fill = fill(BAND if r % 2 else "FFFFFF")


def _leads(ws, leads, calls, cur):
    heads = ["Créé le", "Prospect", "Segment", "Source", "Campagne", "Ad set", "Pub", "Qualifié", "Booking", "1er appel", "Statut", "Outcome", "Montant"]
    title(ws, "Leads · de la pub à l'encaissé", len(heads))
    for i, h in enumerate(heads, 1):
        c = ws.cell(3, i, h); c.fill = fill(NAVY); c.font = Font(name="Arial", bold=True, color="FFFFFF"); ws.column_dimensions[CL(i)].width = 15
    by: Dict[str, list] = {}
    for c in sorted(calls, key=lambda c: c["date"]):
        by.setdefault(c["lead_id"], []).append(c)
    for r, l in enumerate(sorted(leads, key=lambda l: l["created"], reverse=True), 4):
        cs = by.get(l["id"], [])
        final = next((c for c in reversed(cs) if c["status"] == "held"), cs[-1] if cs else None)
        vals = [l["created"], l["name"], l["segment"], l["source"], l["campaign"], l["adset"], l["ad"], "oui" if l["qualified"] else "non",
                {"self": "Auto", "team": "Équipe"}.get(l.get("booked_by"), ""), cs[0]["date"] if cs else None,
                STATUS_FR.get(final["status"]) if final else None, final.get("outcome") if final else None, final.get("amount") if final else None]
        for i, v in enumerate(vals, 1):
            c = ws.cell(r, i, v); c.fill = fill(BAND if r % 2 else "FFFFFF")
    ws.auto_filter.ref = "A3:M%d" % (3 + max(len(leads), 1))
    ws.freeze_panes = "C4"


def _objectifs(ws, cfg, m, cur):
    title(ws, "Objectifs et projecteur", 6)
    for i, h in enumerate(["Indicateur", "Objectif", "Sens", "Actuel", "Statut"], 1):
        c = ws.cell(3, i, h); c.fill = fill(NAVY); c.font = Font(name="Arial", bold=True, color="FFFFFF"); ws.column_dimensions[CL(i)].width = 18
    r = 4
    for k, g in cfg.get("goals", {}).items():
        st = M.goal_status(k, m.get(k), cfg["goals"])
        vals = [M.INFO[k][1], g["target"], "plus haut" if g.get("direction", "higher") == "higher" else "plus bas", m.get(k), {"good": "Atteint", "mid": "Proche", "bad": "Loin", "none": ""}[st]]
        for i, v in enumerate(vals, 1):
            c = ws.cell(r, i, v)
            if i in (2, 4):
                c.number_format = numfmt(M.INFO[k][3], cur)
            if i == 5:
                c.fill = fill(STATUS_FILL[st][0]); c.font = Font(color=STATUS_FILL[st][1], bold=True)
        r += 1
    r += 2
    ws.cell(r, 1, "Projecteur : du CA visé au budget pub").font = Font(name="Arial", bold=True, size=12)
    pj = cfg.get("projector", {})
    rates = {"avg_basket": m.get("avg_basket") or pj.get("avg_basket", 500), "close_pct": m.get("close_pct") or pj.get("close_pct", 0.25),
             "show_pct": (1 - m["noshow_pct"]) if m.get("noshow_pct") is not None else pj.get("show_pct", 0.75),
             "book_pct": m.get("book_pct") or pj.get("book_pct", 0.3), "cpl": m.get("cpl") or pj.get("cpl", 10)}
    r += 1
    for label, v in M.projector(pj.get("target_revenue", 20000), rates):
        ws.cell(r, 1, label)
        c = ws.cell(r, 2, round(v, 2) if label in ("CA visé", "Budget pub") else int(v + 0.999))
        c.fill = fill(INPUT if label == "CA visé" else BAND)
        if label in ("CA visé", "Budget pub"):
            c.number_format = numfmt("cur", cur)
        r += 1


def _dashboard(ws, m, prev, cfg, period, s, e, segment, cur):
    title(ws, "Dashboard", 6)
    ws["A3"], ws["B3"], ws["C3"], ws["D3"], ws["E3"], ws["F3"] = "Période", period, "Du / au", "%s → %s" % (s.isoformat(), (e - timedelta(days=1)).isoformat()), "Segment", segment or "Tous"
    for c in ("A3", "C3", "E3"):
        ws[c].font = Font(bold=True, color="6B7280")
    for c in ("B3", "F3"):
        ws[c].fill = fill(INPUT)
    for i in range(1, 7):
        ws.column_dimensions[CL(i)].width = 20
    for n, k in enumerate(M.KPIS):
        row = 5 + (n // 6) * 3
        col = 1 + n % 6
        st = M.goal_status(k, m.get(k), cfg.get("goals", {}))
        lab = ws.cell(row, col, M.INFO[k][1].upper()); lab.font = Font(size=8, color="6B7280", bold=True); lab.fill = fill(STATUS_FILL[st][0])
        val = ws.cell(row + 1, col, m.get(k)); val.number_format = numfmt(M.INFO[k][3], cur)
        val.font = Font(size=18, bold=True, color=STATUS_FILL[st][1]); val.fill = fill(STATUS_FILL[st][0]); val.alignment = Alignment(horizontal="left")
        p = prev.get(k)
        if m.get(k) is not None and p:
            d = (m[k] - p) / abs(p)
            txt = "%s %+.0f %% vs préc." % ("▲" if d >= 0 else "▼", d * 100)
        else:
            txt = "n/d"
        dl = ws.cell(row + 2, col, txt); dl.font = Font(size=8, color="6B7280"); dl.fill = fill(STATUS_FILL[st][0])
        ws.row_dimensions[row + 1].height = 28


def _style_series(chart, line_idx=()):
    for i, s in enumerate(chart.series):
        color = SERIES[i % len(SERIES)]
        if isinstance(chart, LineChart):
            s.graphicalProperties.line.solidFill = color; s.graphicalProperties.line.width = 28000; s.smooth = False
        else:
            s.graphicalProperties.solidFill = color


def _ref(ws, col, n):
    return Reference(ws, min_col=col, min_row=3, max_row=3 + n)


def _charts(dash, heb, cm, n, seg_ws, scm, ns):
    cats = Reference(heb, min_col=1, min_row=4, max_row=3 + n)

    def mk(cls, ttl, keys, ws=heb, c=cats, count=n):
        ch = cls(); ch.title = ttl; ch.legend.position = "b"; ch.height = 7.2; ch.width = 11.8
        for k in keys:
            ch.add_data(_ref(ws, (cm if ws is heb else scm)[k], count), titles_from_data=True)
        ch.set_categories(c)
        ch.x_axis.delete = False; ch.y_axis.delete = False
        ch.y_axis.majorGridlines = None if cls is LineChart else ch.y_axis.majorGridlines
        _style_series(ch)
        return ch

    c1 = mk(BarChart, "Dépense et coût par lead", ["spend"])
    l1 = mk(LineChart, "", ["cpl"])
    l1.y_axis.axId = 200; l1.y_axis.crosses = "max"; l1.legend = None
    c1 += l1
    c1.series[0].graphicalProperties.solidFill = SERIES[0]
    l1.series[0].graphicalProperties.line.solidFill = SERIES[3]
    c2 = mk(LineChart, "Leads et bookés", ["leads", "booked"])
    c3 = mk(BarChart, "Appels, tenus, no-show", ["calls", "held", "noshow"])
    c4 = mk(BarChart, "CA signé", ["revenue"])
    c5 = mk(LineChart, "Close % et no-show %", ["close_pct", "noshow_pct"])
    cats2 = Reference(seg_ws, min_col=1, min_row=4, max_row=3 + ns)
    c6 = mk(BarChart, "CA par segment", ["revenue"], ws=seg_ws, c=cats2, count=ns)
    for i, ch in enumerate([c1, c2, c3, c4, c5, c6]):
        dash.add_chart(ch, "%s%d" % ("A" if i % 2 == 0 else "D", 15 + (i // 2) * 16))
