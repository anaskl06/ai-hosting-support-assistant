# Vala Bleu — Assistant Intelligent de Support Client

Plateforme d'automatisation du support client pour services d'hébergement web, combinant un LLM (Groq), l'orchestration de workflows (n8n), un backend Flask/SQLite, un dashboard analytique Streamlit et un widget de chat intégrable sur site web.

**Auteur** : Anas Karmal — ENSA Agadir, filière Sciences de Données, Big Data et IA
**Entreprise d'accueil** : Vala Bleu — Creative Internet Solutions
**Période** : Août 2026

---

## Sommaire

- [Architecture générale](#architecture-générale)
- [Fonctionnalités](#fonctionnalités)
- [Stack technique](#stack-technique)
- [Structure du projet](#structure-du-projet)
- [Installation](#installation)
- [Utilisation](#utilisation)
- [Sécurité](#sécurité)
- [Limitations connues](#limitations-connues)

---

## Architecture générale

```
Widget de chat (HTML/CSS/JS)
        │  POST /chat
        ▼
API Flask (validation, secret masqué)
        │  POST + header d'authentification
        ▼
Orchestration n8n (Webhook, historique de conversation)
        │
        ▼
LLM Groq (génération de réponse + catégorisation + priorité, JSON structuré)
        │
        ▼
Flask + SQLite (persistance : tickets, statuts, erreurs système)
        │
        ▼
Dashboard Streamlit (KPIs, graphiques, monitoring, gestion des statuts)
```

En parallèle : un workflow n8n dédié (**Error Handler**) capte toute erreur du workflow principal, la journalise en base et envoie une alerte email. Une escalade automatique par email est également déclenchée pour tout ticket classé en priorité haute.

## Fonctionnalités

- **Réponse automatique par IA** : chaque message client est traité par un LLM (Groq, modèle `openai/gpt-oss-120b`) qui génère une réponse professionnelle
- **Catégorisation automatique** : panne technique / facturation / question générale
- **Évaluation de priorité automatique** : haute / moyenne / basse
- **Historique de conversation** : le contexte des échanges précédents est transmis au LLM pour des réponses cohérentes sur plusieurs tours
- **Escalade automatique** : email envoyé à un agent humain pour tout ticket priorité haute
- **Suivi par email** : le client peut laisser son email pour être notifié à la résolution de son ticket
- **Gestion des tickets** : changement de statut (nouveau / en cours / résolu) depuis le dashboard
- **Dashboard analytique** : KPIs, répartition par catégorie/priorité/statut, évolution temporelle, analyse de mots-clés, export CSV
- **Monitoring système** : historique des incidents techniques (erreurs Groq, Flask, n8n), journalisés et notifiés automatiquement
- **Widget de chat intégrable** : interface conversationnelle autonome (HTML/CSS/JS), aux couleurs de l'entreprise, prête à intégrer sur le site web

## Stack technique

| Composant | Technologie |
|---|---|
| Orchestration | n8n (self-hosted) |
| Intelligence artificielle | Groq API (LLM `openai/gpt-oss-120b`) |
| Backend | Python / Flask |
| Base de données | SQLite |
| Dashboard | Streamlit, Plotly, Pandas |
| Frontend widget | HTML5 / CSS3 / JavaScript |
| Sécurité | python-dotenv, Header Auth (n8n), CORS (flask-cors) |
| Notifications | Gmail (via n8n) |

## Structure du projet

```
projet-stage-support/
├── backend/
│   ├── app.py                 # API Flask (routes /add_ticket, /tickets, /chat, /errors...)
│   ├── .env.example                    # Exemple de configuration
│   ├── requirements.txt
│
├── dashboard/
│   ├── dashboard.py            # Dashboard Streamlit
│   ├── .streamlit/config.toml  # Thème visuel
│
├── workflows_n8n/
│   ├── support-client.json     # Workflow principal (export n8n)
│   └── error-handler.json      # Workflow de gestion d'erreurs
│
├── chatbot/
│   ├── index.html
│   ├── style.css
│   ├── scripts.js
│   
├── data/                        # Données locales — non versionnées
│   └── assistant.db             # Base SQLite (tickets, statuts, erreurs)
│
├── docs/
│   └── ARCHITECTURE.md          # Documentation technique détaillée
│
├── scripts_python/
│   └── check_environment.py     # Script de vérification avant démo
│
|── README.md
|
├── .gitignore

## Installation

### 1. Backend Flask

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

Créer un fichier `.env` dans `backend/` :
```
DB_PATH=../data/assistant.db
N8N_WEBHOOK_URL=http://localhost:5678/webhook/<votre-id>
N8N_WEBHOOK_SECRET=<clé secrète partagée avec n8n>
```

Lancer le serveur :
```bash
python app.py
```

### 2. Dashboard Streamlit

```bash
cd dashboard
python -m venv venv
venv\Scripts\activate
pip install streamlit requests pandas plotly
streamlit run dashboard.py
```

### 3. n8n

Importer les workflows depuis `workflows_n8n/` dans une instance n8n locale (`n8n start`), configurer les credentials (Groq API, Gmail), et publier les deux workflows (`Support-Client` et `Support - Error Handler`), en reliant le second au premier via *Settings → Error Workflow*.

### 4. Widget

Ouvrir `chatbot/index.html` dans un navigateur après avoir renseigné l'URL de l'API Flask dans `script.js`.

## Utilisation

1. Le client ouvre le widget de chat et pose une question
2. La requête transite par Flask, puis n8n, qui interroge le LLM Groq
3. La réponse (avec catégorie et priorité) est renvoyée au client et stockée en base
4. L'équipe support consulte et gère les tickets depuis le dashboard Streamlit
5. Les incidents système sont visibles dans l'onglet Monitoring du dashboard

## Sécurité

- Les clés API et secrets sont stockés dans un fichier `.env` non versionné
- Un fichier `.env.example` est fourni comme modèle de configuration
- Le secret du webhook n'est jamais exposé côté client
- CORS est restreint aux origines nécessaires
- Les messages entrants sont validés côté Flask
- Le secret d'authentification du webhook n8n n'est jamais exposé côté client : le widget passe systématiquement par l'API Flask, qui seule connaît la clé
- CORS restreint aux origines nécessaires
- Validation des messages entrants côté Flask (longueur maximale, présence du contenu)

## Limitations connues

- Le canal WhatsApp Business ou une intégration CRM n'ont pas été développés (hors périmètre du stage)
- Si le serveur Flask est indisponible, la journalisation des erreurs système en base n'est pas possible (le canal email reste néanmoins actif, indépendant de Flask)
- L'historique de conversation est conservé côté navigateur (mémoire de session), pas encore persisté en base de données