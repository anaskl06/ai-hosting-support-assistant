"""
check_environment.py

Script de vérification rapide avant une démonstration ou une soutenance.
Vérifie que tous les services du projet (Flask, n8n, base de données) sont
accessibles et répondent correctement, avant de commencer une démo en direct.

Usage :
    python check_environment.py
"""

import os
import sqlite3
import sys

import requests
from dotenv import load_dotenv

load_dotenv()

FLASK_URL = "http://127.0.0.1:5000"
N8N_BASE_URL = "http://localhost:5678"
DB_PATH = os.getenv("DB_PATH", "../data/assistant.db")


def check(label, condition, detail=""):
    status = "OK " if condition else "ECHEC"
    print(f"[{status}] {label}" + (f" — {detail}" if detail else ""))
    return condition


def check_flask():
    try:
        response = requests.get(f"{FLASK_URL}/tickets", timeout=5)
        return check(
            "API Flask (/tickets)",
            response.status_code == 200,
            f"code {response.status_code}",
        )
    except requests.exceptions.RequestException as e:
        return check("API Flask (/tickets)", False, str(e))


def check_flask_errors_route():
    try:
        response = requests.get(f"{FLASK_URL}/errors", timeout=5)
        return check(
            "API Flask (/errors)",
            response.status_code == 200,
            f"code {response.status_code}",
        )
    except requests.exceptions.RequestException as e:
        return check("API Flask (/errors)", False, str(e))


def check_n8n():
    try:
        response = requests.get(N8N_BASE_URL, timeout=5)
        return check(
            "Interface n8n accessible",
            response.status_code < 500,
            f"code {response.status_code}",
        )
    except requests.exceptions.RequestException as e:
        return check("Interface n8n accessible", False, str(e))


def check_database():
    if not os.path.exists(DB_PATH):
        return check("Base de données SQLite", False, f"fichier introuvable : {DB_PATH}")

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('tickets', 'erreurs_systeme')"
        )
        tables = {row[0] for row in cursor.fetchall()}
        conn.close()

        missing = {"tickets", "erreurs_systeme"} - tables
        if missing:
            return check("Tables SQLite", False, f"manquantes : {missing}")
        return check("Tables SQLite (tickets, erreurs_systeme)", True)
    except sqlite3.Error as e:
        return check("Base de données SQLite", False, str(e))


def check_env_vars():
    required = ["DB_PATH", "N8N_WEBHOOK_URL", "N8N_WEBHOOK_SECRET"]
    missing = [var for var in required if not os.getenv(var)]
    return check(
        "Variables d'environnement (.env)",
        not missing,
        f"manquantes : {missing}" if missing else "",
    )


def main():
    print("Vérification de l'environnement — Vala Bleu Support IA\n")

    results = [
        check_env_vars(),
        check_database(),
        check_flask(),
        check_flask_errors_route(),
        check_n8n(),
    ]

    print()
    if all(results):
        print("Tout est prêt pour la démonstration.")
        sys.exit(0)
    else:
        print("Des points nécessitent une vérification avant de démarrer.")
        sys.exit(1)


if __name__ == "__main__":
    main()