"""Données de démonstration, ENTIÈREMENT FICTIVES : une enseigne imaginaire de salles de sport qui vend des abonnements."""
from __future__ import annotations
import json
import os
import random
from datetime import date, timedelta

SEGMENTS = ["Étudiants", "Familles", "Entreprises"]
CLOSERS = ["Closer A", "Closer B"]
OBJECTIONS = ["Prix", "Temps", "Doit en parler", "Concurrent", "Pas intéressé"]
BASKET = {"Étudiants": 290, "Familles": 540, "Entreprises": 1200}


def generate(path: str, seed: int = 7, days: int = 58, end: str = "2026-11-27") -> dict:
    rnd = random.Random(seed)
    last = date.fromisoformat(end)
    first = last - timedelta(days=days - 1)
    leads, calls, ads = [], [], []
    n = 0
    for i in range(days):
        d = first + timedelta(days=i)
        for s_i, seg in enumerate(SEGMENTS):
            camp = "Abonnements %s" % seg
            for a_i in range(2):
                adset = "%s · Audience %d" % (seg, a_i + 1)
                for k in range(2):
                    ad = "Créative %s%d" % ("AB"[a_i], k + 1)
                    spend = round(rnd.uniform(6, 18), 2)
                    ads.append({"date": d.isoformat(), "campaign": camp, "adset": adset, "ad": ad, "segment": seg,
                                "spend": spend, "impressions": int(spend * rnd.uniform(70, 110)),
                                "clicks": int(spend * rnd.uniform(1.0, 2.2))})
                    for _ in range(rnd.choice([0, 0, 1, 1, 2])):
                        n += 1
                        lid = "L%04d" % n
                        paid = rnd.random() < 0.9
                        booked_by = rnd.choices(["", "self", "team"], [0.35, 0.25, 0.4])[0]
                        lead = {"id": lid, "name": "Prospect %03d" % n, "created": d.isoformat(), "segment": seg,
                                "source": "pub" if paid else "organique", "campaign": camp, "adset": adset, "ad": ad,
                                "qualified": rnd.random() < 0.6, "booked_by": booked_by}
                        leads.append(lead)
                        if booked_by:
                            cd = d + timedelta(days=rnd.randint(1, 3))
                            if cd > last:
                                cd = last
                            st = rnd.choices(["held", "no_show", "canceled", "rescheduled"], [0.62, 0.2, 0.08, 0.1])[0]
                            calls.append({"id": "C%04d-1" % n, "lead_id": lid, "date": cd.isoformat(), "closer": rnd.choice(CLOSERS),
                                          "status": st, "outcome": None, "amount": None, "objection": None, "r2_date": None})
                            if st in ("no_show", "rescheduled") and rnd.random() < 0.7:
                                cd2 = min(cd + timedelta(days=2), last)
                                calls.append({"id": "C%04d-2" % n, "lead_id": lid, "date": cd2.isoformat(), "closer": calls[-1]["closer"],
                                              "status": "held", "outcome": None, "amount": None, "objection": None, "r2_date": None})
    for c in calls:
        if c["status"] == "held" and rnd.random() < 0.9:
            r = rnd.random()
            seg = next(l["segment"] for l in leads if l["id"] == c["lead_id"])
            if r < 0.28:
                c.update(outcome="Signé", amount=BASKET[seg] + rnd.choice([-50, 0, 60]))
            elif r < 0.8:
                c.update(outcome="Perdu", objection=rnd.choice(OBJECTIONS))
            elif r < 0.9:
                c.update(outcome="R2", r2_date=(date.fromisoformat(c["date"]) + timedelta(days=3)).isoformat())
            else:
                c.update(outcome="Offre envoyée")
    data = {"leads": leads, "calls": calls, "ads": ads}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return data
