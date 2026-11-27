#!/usr/bin/env python3
"""Point d'entrée : python3 scripts/salesdash.py demo|sync [options]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from salesdash.cli import main
main()
