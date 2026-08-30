from flask import Flask, request, jsonify
import sqlite3
from datetime import datetime
import os
from dotenv import load_dotenv
load_dotenv()
import requests
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DB_PATH = os.getenv("DB_PATH", "../assistant.db")

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL")
N8N_WEBHOOK_SECRET = os.getenv("N8N_WEBHOOK_SECRET")


@app.route("/add_ticket", methods=["POST"])
def add_ticket():

    data = request.get_json()

    message = data.get("message")
    reponse_ia = data.get("reponse_ia")
    categorie = data.get("categorie")
    priorite = data.get("priorite")
    email_client = data.get("email_client")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO tickets
        (
            date_creation,
            message_client,
            reponse_ia,
            categorie,
            priorite,
            email_client
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now().isoformat(),
            message,
            reponse_ia,
            categorie,
            priorite,
            email_client
        )
    )

    conn.commit()

    ticket_id = cursor.lastrowid

    conn.close()

    return jsonify({
        "status": "success",
        "ticket_id": ticket_id
    }), 201

@app.route("/tickets", methods=["GET"])
def get_tickets():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tickets ORDER BY date_creation DESC")
    rows = cursor.fetchall()
    conn.close()

    tickets = [dict(row) for row in rows]
    return jsonify(tickets), 200

@app.route("/tickets/<int:ticket_id>", methods=["PUT"])
def update_ticket_status(ticket_id):
    data = request.get_json()
    nouveau_statut = data.get("statut")

    if nouveau_statut not in ["nouveau", "en_cours", "resolu"]:
        return jsonify({"error": "Statut invalide"}), 400

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE tickets SET statut = ? WHERE id = ?",
        (nouveau_statut, ticket_id)
    )
    conn.commit()

    if cursor.rowcount == 0:
        conn.close()
        return jsonify({"error": "Ticket introuvable"}), 404

    conn.close()
    return jsonify({"status": "success", "id": ticket_id, "statut": nouveau_statut}), 200

@app.route("/log_error", methods=["POST"])
def log_error():
    data = request.get_json()
    workflow = data.get("workflow")
    node = data.get("node")
    message_erreur = data.get("message_erreur")
    execution_id = data.get("execution_id")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO erreurs_systeme
        (date_erreur, workflow, node, message_erreur, execution_id)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            datetime.now().isoformat(),
            workflow,
            node,
            message_erreur,
            execution_id
        )
    )
    conn.commit()
    error_id = cursor.lastrowid
    conn.close()

    return jsonify({
        "status": "success",
        "error_id": error_id
    }), 201

@app.route("/errors", methods=["GET"])
def get_errors():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM erreurs_systeme
        ORDER BY date_erreur DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    return jsonify([dict(row) for row in rows]), 200

@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True) or {}

    message = data.get("message", "").strip()
    history = data.get("history", [])

    # Vérifier le message
    if not message:
        return jsonify({
            "error": "Message vide"
        }), 400

    # Limiter la taille du message
    if len(message) > 2000:
        return jsonify({
            "error": "Message trop long (maximum 2000 caractères)"
        }), 400

    # Vérifier l'historique
    if not isinstance(history, list):
        history = []

    # Garder uniquement les 10 derniers messages
    history = history[-10:]

    try:
        response = requests.post(
            N8N_WEBHOOK_URL,
            json={
                "message": message,
                "history": history,
                "source": "vala-bleu-widget"
            },
            headers={
                "X-Widget-Key": N8N_WEBHOOK_SECRET
            },
            timeout=30
        )

        try:
            response_data = response.json()

        except ValueError:
            return jsonify({
                "error": "Réponse invalide du service"
            }), 502

        return jsonify(
            response_data
        ), response.status_code

    except requests.exceptions.Timeout:
        return jsonify({
            "error": "Le service met trop de temps à répondre"
        }), 504

    except requests.exceptions.RequestException:
        return jsonify({
            "error": "Service temporairement indisponible"
        }), 503


@app.route("/tickets/<int:ticket_id>/email", methods=["PUT"])
def update_ticket_email(ticket_id):

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip()

    if not email:
        return jsonify({
            "error": "Email requis"
        }), 400

    conn = sqlite3.connect(DB_PATH)

    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE tickets
        SET email_client = ?
        WHERE id = ?
        """,
        (
            email,
            ticket_id
        )
    )

    conn.commit()

    if cursor.rowcount == 0:

        conn.close()

        return jsonify({
            "error": "Ticket introuvable"
        }), 404

    conn.close()

    return jsonify({
        "status": "success",
        "message": "Email enregistré"
    }), 200

import requests  # Assure-toi que 'requests' est importé au début de ton app.py

@app.route("/notify_client", methods=["POST"])
def notify_client():
    data = request.get_json(silent=True) or {}
    ticket_id = data.get("ticket_id")

    if not ticket_id:
        return jsonify({"error": "Ticket ID requis"}), 400

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,))
    ticket = cursor.fetchone()
    
    # Marquer le ticket comme résolu en base
    cursor.execute("UPDATE tickets SET statut = 'resolu' WHERE id = ?", (ticket_id,))
    conn.commit()
    conn.close()

    if not ticket:
        return jsonify({"error": "Ticket introuvable"}), 404

    if not ticket["email_client"]:
        return jsonify({"error": "Aucun email associé à ce ticket"}), 400

    # Appel vers le second Webhook n8n qui envoie le mail
    try:
        n8n_url = "http://127.0.0.1:5678/webhook/notify-client"  # URL à adapter selon ton port n8n
        requests.post(
            n8n_url,
            json={
                "ticket_id": ticket_id,
                "email": ticket["email_client"],
                "message_client": ticket["message_client"]
            },
            timeout=5
        )
        return jsonify({"status": "success", "message": "Ticket résolu et client notifié."}), 200
    except Exception as e:
        print(f"Erreur d'envoi n8n: {e}")
        return jsonify({"status": "warning", "message": "Ticket résolu mais échec de la notification email."}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)