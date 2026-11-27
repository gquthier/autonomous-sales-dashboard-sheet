"""Adaptateur Google Sheets pour l'onglet Closing (lecture/écriture par plages). Nécessite `pip install google-auth requests`.
NON testé contre une vraie feuille dans ce dépôt (aucune clé en démo) : voir references/05-test-bout-en-bout.md pour le protocole d'essai.

Rappels (references/pieges.md) : la feuille doit être créée avec un compte humain puis partagée au compte de service ;
regrouper les écritures en un seul values:batchUpdate ; réessayer sur 429."""
from __future__ import annotations
import os
import time

from .store import SheetStore

COLS = ["date", "prospect", "segment", "closer", "status", "outcome", "amount", "objection", "r2_date", "sync"]
HEADERS = ["Date", "Prospect", "Segment", "Closer", "Statut", "Outcome", "Montant", "Objection", "Date R2", "Sync"]
API = "https://sheets.googleapis.com/v4/spreadsheets"


class GoogleSheetStore(SheetStore):
    def __init__(self, spec: dict):
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
        key = os.environ["GOOGLE_APPLICATION_CREDENTIALS"]
        creds = service_account.Credentials.from_service_account_file(key, scopes=["https://www.googleapis.com/auth/spreadsheets"])
        self.s = AuthorizedSession(creds)
        self.id = os.environ["SPREADSHEET_ID"]
        self.tab = spec.get("tab", "Closing")
        self.first = int(spec.get("first_row", 4))

    def _call(self, method, path, body=None, params=None, tries=4):
        for i in range(tries):
            r = self.s.request(method, "%s/%s%s" % (API, self.id, path), json=body, params=params)
            if r.status_code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(15 * (i + 1)); continue
            r.raise_for_status()
            return r.json()

    def read_closing(self):
        rng = "'%s'!A%d:K" % (self.tab, self.first)
        vals = self._call("GET", "/values/%s" % rng, params={"valueRenderOption": "UNFORMATTED_VALUE"}).get("values", [])
        rows = {}
        for v in vals:
            v = list(v) + [None] * (11 - len(v))
            if v[10]:  # colonne K masquée : identifiant de l'appel
                rows[str(v[10])] = dict(zip(COLS, v[:10]))
        return rows

    def write_closing(self, rows):
        status_fr = {"held": "Tenu", "no_show": "Pas venu", "canceled": "Annulé", "rescheduled": "Reporté", "scheduled": "Prévu"}
        data = []
        for cid, r in sorted(rows.items(), key=lambda kv: kv[1]["date"], reverse=True):
            r = dict(r); r["status"] = status_fr.get(r["status"], r["status"])
            data.append([r.get(c) if r.get(c) is not None else "" for c in COLS] + [cid])
        # Statut lu en retour : on garde la clé interne dans la lecture, l'affichage reste français
        body = {"valueInputOption": "RAW", "data": [{"range": "'%s'!A%d" % (self.tab, self.first), "values": data}]}
        self._call("POST", "/values:batchUpdate", body)
