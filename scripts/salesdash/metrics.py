"""Indicateurs. Définitions de référence (voir references/04-definitions.md) :
- no-show réel : compté PAR PROSPECT. Un prospect qui rate un appel puis vient (ou dont l'appel est reporté) n'est pas un absent.
- booking auto : lead qui réserve seul, sans appel de l'équipe (booked_by == "self").
"""
from __future__ import annotations
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

D = date.fromisoformat

# (clé, en-tête, famille, format) ; l'ordre = l'ordre des colonnes
METRICS: List[Tuple[str, str, str, str]] = [
    ("spend", "Dépense", "Pub", "cur"), ("impressions", "Impr.", "Pub", "int"), ("clicks", "Clics", "Pub", "int"),
    ("ctr", "CTR", "Pub", "pct"), ("cpc", "CPC", "Pub", "cur2"),
    ("leads", "Leads", "Leads", "int"), ("qualified", "Qualifiés", "Leads", "int"), ("qual_pct", "% qualifiés", "Leads", "pct"),
    ("cpl", "CPL", "Leads", "cur2"),
    ("booked", "Bookés", "Booking", "int"), ("book_pct", "% booking", "Booking", "pct"), ("cost_call", "Coût / call", "Booking", "cur2"),
    ("auto", "Bookés seuls", "Booking", "int"), ("auto_pct", "Booking auto", "Booking", "pct"),
    ("prospects", "Prospects", "Présence", "int"), ("shown", "Venus", "Présence", "int"), ("noshow", "No-show réel", "Présence", "int"),
    ("noshow_pct", "% no-show", "Présence", "pct"),
    ("calls", "Appels", "Agenda", "int"), ("held", "Tenus", "Agenda", "int"), ("canceled", "Annulés", "Agenda", "int"),
    ("rescheduled", "Reportés", "Agenda", "int"), ("cancel_pct", "% annulés", "Agenda", "pct"),
    ("offers", "Offres", "Closing", "int"), ("signed", "Signés", "Closing", "int"), ("lost", "Perdus", "Closing", "int"),
    ("close_pct", "Close %", "Closing", "pct"),
    ("revenue", "CA signé", "Finance", "cur"), ("avg_basket", "Panier moyen", "Finance", "cur"), ("roas", "ROAS", "Finance", "x"),
    ("cac", "Coût / vente", "Finance", "cur"),
    ("paid_leads", "Leads pub", "Sources", "int"), ("organic_leads", "Leads organiques", "Sources", "int"),
    ("paid_pct", "Part pub", "Sources", "pct"),
]
KEYS = [m[0] for m in METRICS]
INFO = {m[0]: m for m in METRICS}
FAMILIES: List[str] = []
for _m in METRICS:
    if _m[2] not in FAMILIES:
        FAMILIES.append(_m[2])

# 18 chiffres clés du Dashboard
KPIS = ["spend", "leads", "cpl", "qual_pct", "booked", "auto_pct", "cost_call", "calls", "held",
        "noshow_pct", "cancel_pct", "offers", "signed", "close_pct", "revenue", "avg_basket", "roas", "cac"]


def _div(a, b):
    return (a / b) if b else None


def compute(leads: list, calls: list, ads: list, start: date, end: date, segment: Optional[str] = None) -> Dict[str, Optional[float]]:
    """Indicateurs de la période [start, end[ (end exclu), éventuellement pour un seul segment."""
    def inw(d):
        return start <= D(d) < end

    def seg(x):
        return segment in (None, "", "Tous") or x.get("segment") == segment

    L = [l for l in leads if inw(l["created"]) and seg(l)]
    A = [a for a in ads if inw(a["date"]) and seg(a)]
    lead_seg = {l["id"]: l.get("segment") for l in leads}
    C = [c for c in calls if inw(c["date"]) and (segment in (None, "", "Tous") or lead_seg.get(c["lead_id"]) == segment)]
    m: Dict[str, Optional[float]] = {}
    m["spend"] = sum(a["spend"] for a in A)
    m["impressions"] = sum(a["impressions"] for a in A)
    m["clicks"] = sum(a["clicks"] for a in A)
    m["ctr"] = _div(m["clicks"], m["impressions"])
    m["cpc"] = _div(m["spend"], m["clicks"])
    m["leads"] = len(L)
    m["qualified"] = sum(1 for l in L if l.get("qualified"))
    m["qual_pct"] = _div(m["qualified"], m["leads"])
    m["paid_leads"] = sum(1 for l in L if l.get("source") == "pub")
    m["organic_leads"] = m["leads"] - m["paid_leads"]
    m["paid_pct"] = _div(m["paid_leads"], m["leads"])
    m["cpl"] = _div(m["spend"], m["paid_leads"])
    m["booked"] = sum(1 for l in L if l.get("booked_by"))
    m["book_pct"] = _div(m["booked"], m["leads"])
    paid_booked = sum(1 for l in L if l.get("booked_by") and l.get("source") == "pub")
    m["cost_call"] = _div(m["spend"], paid_booked)
    m["auto"] = sum(1 for l in L if l.get("booked_by") == "self")
    m["auto_pct"] = _div(m["auto"], m["leads"])
    # présence : par prospect
    by_lead: Dict[str, List[dict]] = {}
    for c in C:
        by_lead.setdefault(c["lead_id"], []).append(c)
    shown = noshow = 0
    for cs in by_lead.values():
        sts = {c["status"] for c in cs}
        if "held" in sts:
            shown += 1
        elif "no_show" in sts:
            noshow += 1
    m["prospects"] = shown + noshow
    m["shown"], m["noshow"] = shown, noshow
    m["noshow_pct"] = _div(noshow, shown + noshow)
    m["calls"] = len(C)
    m["held"] = sum(1 for c in C if c["status"] == "held")
    m["canceled"] = sum(1 for c in C if c["status"] == "canceled")
    m["rescheduled"] = sum(1 for c in C if c["status"] == "rescheduled")
    m["cancel_pct"] = _div(m["canceled"], m["calls"])
    held = [c for c in C if c["status"] == "held"]
    m["signed"] = sum(1 for c in held if c.get("outcome") == "Signé")
    m["lost"] = sum(1 for c in held if c.get("outcome") == "Perdu")
    m["offers"] = sum(1 for c in held if c.get("outcome") in ("Offre envoyée", "Signé", "Perdu"))
    m["close_pct"] = _div(m["signed"], m["held"])
    m["revenue"] = sum((c.get("amount") or 0) for c in held if c.get("outcome") == "Signé")
    m["avg_basket"] = _div(m["revenue"], m["signed"])
    m["roas"] = _div(m["revenue"], m["spend"])
    m["cac"] = _div(m["spend"], m["signed"])
    return m


def monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def month_start(d: date) -> date:
    return d.replace(day=1)


def next_month(d: date) -> date:
    return (d.replace(day=28) + timedelta(days=4)).replace(day=1)


def buckets(kind: str, lo: date, hi: date) -> List[Tuple[str, date, date]]:
    """Périodes couvrant [lo, hi] : (étiquette, début, fin exclue)."""
    out = []
    if kind == "day":
        d = lo
        while d <= hi:
            out.append((d.strftime("%a %d/%m"), d, d + timedelta(days=1)))
            d += timedelta(days=1)
    elif kind == "week":
        d = monday(lo)
        while d <= hi:
            out.append(("S%02d · %s" % (d.isocalendar()[1], d.strftime("%d/%m")), d, d + timedelta(days=7)))
            d += timedelta(days=7)
    else:
        d = month_start(lo)
        while d <= hi:
            n = next_month(d)
            out.append((d.strftime("%m/%Y"), d, n))
            d = n
    return out


def previous_period(start: date, end: date) -> Tuple[date, date]:
    n = end - start
    return start - n, start


def goal_status(key: str, value, goals: dict) -> str:
    """good / mid / bad / none selon l'objectif de la config ({target, direction})."""
    g = goals.get(key)
    if g is None or value is None:
        return "none"
    t = g["target"]
    if g.get("direction", "higher") == "higher":
        return "good" if value >= t else ("mid" if value >= t * 0.85 else "bad")
    return "good" if value <= t else ("mid" if value <= t * 1.15 else "bad")


def by_segment(leads, calls, ads, start, end, segments):
    return [(s, compute(leads, calls, ads, start, end, s)) for s in segments]


def by_closer(calls: list, start: date, end: date, closers: List[str]) -> List[Tuple[str, dict]]:
    """Stats par closer, façon Closer Tracker."""
    out = []
    for name in closers:
        C = [c for c in calls if c.get("closer") == name and start <= D(c["date"]) < end]
        held = [c for c in C if c["status"] == "held"]
        by_lead: Dict[str, set] = {}
        for c in C:
            by_lead.setdefault(c["lead_id"], set()).add(c["status"])
        shown = sum(1 for s in by_lead.values() if "held" in s)
        ns = sum(1 for s in by_lead.values() if "held" not in s and "no_show" in s)
        signed = [c for c in held if c.get("outcome") == "Signé"]
        rev = sum(c.get("amount") or 0 for c in signed)
        objs: Dict[str, int] = {}
        for c in held:
            if c.get("objection"):
                objs[c["objection"]] = objs.get(c["objection"], 0) + 1
        top = max(objs.items(), key=lambda kv: kv[1])[0] if objs else None
        out.append((name, {
            "calls": len(C), "held": len(held), "show_pct": _div(shown, shown + ns),
            "offers": sum(1 for c in held if c.get("outcome") in ("Offre envoyée", "Signé", "Perdu")),
            "signed": len(signed), "close_pct": _div(len(signed), len(held)), "revenue": rev,
            "avg_basket": _div(rev, len(signed)), "top_objection": top,
            "r2": sum(1 for c in held if c.get("outcome") == "R2"),
        }))
    return out


def projector(target_revenue: float, rates: dict) -> List[Tuple[str, float]]:
    """CA visé -> ventes -> appels tenus -> appels bookés -> leads -> budget pub.
    rates : avg_basket, close_pct, show_pct, book_pct, cpl (observés sur la période, ou valeurs par défaut)."""
    sales = target_revenue / rates["avg_basket"]
    held = sales / rates["close_pct"]
    booked = held / rates["show_pct"]
    leads = booked / rates["book_pct"]
    budget = leads * rates["cpl"]
    return [("CA visé", target_revenue), ("Ventes", sales), ("Appels tenus", held), ("Appels bookés", booked),
            ("Leads", leads), ("Budget pub", budget)]
