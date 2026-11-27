"""Traducteur de formules : syntaxe anglaise (virgules, point décimal) -> syntaxe d'une feuille en locale à virgule (fr_FR, de_DE...).
Quand on écrit une formule par l'API avec valueInputOption=USER_ENTERED, ou une règle de mise en forme conditionnelle, la locale de la feuille s'applique."""
from __future__ import annotations
import re


def to_locale(formula: str, comma_locale: bool = True) -> str:
    if not comma_locale or not formula.startswith("="):
        return formula
    out, i, n, buf_num = [], 0, len(formula), False
    while i < n:
        ch = formula[i]
        if ch == '"':               # chaîne : recopiée telle quelle ("" = guillemet échappé)
            j = i + 1
            while j < n:
                if formula[j] == '"':
                    if j + 1 < n and formula[j + 1] == '"':
                        j += 2
                        continue
                    break
                j += 1
            out.append(formula[i:j + 1]); i = j + 1; continue
        if ch == "'":               # nom d'onglet entre apostrophes
            j = formula.index("'", i + 1)
            out.append(formula[i:j + 1]); i = j + 1; continue
        if ch == ",":
            out.append(";")
        elif ch == "." and i > 0 and formula[i - 1].isdigit() and i + 1 < n and formula[i + 1].isdigit():
            out.append(",")
        else:
            out.append(ch)
        i += 1
    return "".join(out)
