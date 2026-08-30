# Documentation technique — Architecture du projet

## 1. Vue d'ensemble

Le système repose sur une séparation claire des responsabilités entre cinq composants indépendants, chacun communiquant avec les autres via des API HTTP :

| Composant | Rôle |
|---|---|
| Widget (frontend) | Interface conversationnelle exposée au client final |
| API Flask | Point d'entrée sécurisé, validation des données, persistance |
| n8n | Orchestration du traitement métier (IA, historique, escalade) |
| Groq (LLM) | Génération de réponse en langage naturel, classification |
| Streamlit | Restitution analytique et supervision opérationnelle |

## 2. Flux principal (traitement d'un message client)

1. Le client tape un message dans le widget
2. Le widget envoie `POST /chat` à l'API Flask, avec le message et l'historique de la conversation en cours
3. Flask valide la requête (message non vide, longueur ≤ 2000 caractères) puis relaie la demande à n8n, en ajoutant un en-tête d'authentification (`X-Widget-Key`) dont la valeur reste connue uniquement côté serveur
4. n8n reçoit la requête via un nœud Webhook protégé par Header Auth
5. Le message et l'historique sont formatés et envoyés au LLM Groq, avec des instructions système imposant une sortie JSON structurée (`reponse`, `categorie`, `priorite`)
6. Un nœud conditionnel (`IF`) évalue la priorité : si elle est haute, une alerte email est envoyée à un agent support avant de poursuivre le flux normal
7. Le ticket (message, réponse, catégorie, priorité) est envoyé à Flask, qui l'enregistre dans SQLite
8. n8n renvoie la réponse formatée au widget via le nœud `Respond to Webhook`

## 3. Gestion des erreurs

Un second workflow n8n (`Support - Error Handler`) est déclaré comme *Error Workflow* du workflow principal. Il se déclenche automatiquement en cas d'échec d'un nœud (API Groq indisponible, timeout, erreur de format), et effectue deux actions indépendantes :

- Journalisation de l'erreur dans la table `erreurs_systeme` (via Flask)
- Envoi d'une alerte email (directement par n8n, sans dépendre de Flask)

Cette redondance garantit qu'une panne de Flask n'empêche pas la notification de l'incident, même si elle empêche sa journalisation.

## 4. Choix techniques justifiés

**SQLite plutôt qu'un SGBD serveur** : adapté à un prototype/projet de stage, aucune configuration serveur requise, suffisant pour le volume de données concerné.

**Flask comme intermédiaire entre le widget et n8n** : évite d'exposer la clé d'authentification du webhook côté client (JavaScript exécuté dans le navigateur est intégralement visible). Ce choix ajoute un saut réseau supplémentaire mais élimine un risque de sécurité réel.

**n8n pour l'orchestration plutôt qu'un script Python monolithique** : permet une visualisation claire du flux métier, une modification rapide sans redéploiement de code, et une gestion native des erreurs et des workflows secondaires (escalade, alerting).

**JSON structuré en sortie du LLM** (`response_format: json_object`) : élimine le besoin de parser du texte libre pour extraire la catégorie et la priorité, réduit les erreurs d'interprétation.

## 5. Difficultés rencontrées et solutions

| Difficulté | Cause | Solution |
|---|---|---|
| Perte de données entre nœuds n8n | Un nœud HTTP Request remplace entièrement les données du flux par sa réponse | Référencement explicite des nœuds sources via `$('NomDuNoeud').item.json...` |
| `Invalid JSON` récurrent sur "Respond to Webhook" | Construction manuelle de texte JSON, cassée par les guillemets/apostrophes générés par le LLM | Construction d'un objet JavaScript natif en mode expression, laissant n8n gérer l'échappement |
| Base de données verrouillée (`database is locked`) | Accès concurrent au fichier SQLite (DB Browser resté ouvert pendant les tests) | Fermeture des outils d'inspection pendant les phases de test |
| Node SQLite communautaire non fonctionnel sous Windows | Erreur de compilation native (`better-sqlite3`) | Bascule vers un accès SQLite via le module standard Python (aucune dépendance native) |
| Erreurs CORS lors de l'appel du widget vers Flask | Origines différentes (navigateur local vs API) sans autorisation explicite | Ajout de `flask-cors` sur l'API Flask |
| Workflow d'erreur non déclenché automatiquement | Le réglage *Error Workflow* n'était pas correctement enregistré dans les paramètres du workflow principal | Re-sélection et sauvegarde explicite du paramètre, vérifié par test en conditions réelles (Production URL) |
| Dépréciation du modèle LLM en cours de projet | `llama-3.3-70b-versatile` annoncé en fin de vie par Groq | Migration vers `openai/gpt-oss-120b` |

## 6. Limitations connues

- L'historique de conversation n'est conservé que côté navigateur (perdu à la fermeture de l'onglet)
- La journalisation des erreurs système dépend de la disponibilité de Flask (le canal email reste néanmoins fonctionnel dans ce cas)
- Le secret d'authentification du webhook, bien que non exposé côté client, offre une protection adaptée à un contexte de démonstration — une architecture de production nécessiterait une authentification par utilisateur et un chiffrement TLS de bout en bout

## 7. Pistes d'évolution

- Persistance de l'historique de conversation en base de données, avec identifiant de session
- Authentification des agents support sur le dashboard
- Intégration d'un canal WhatsApp Business en complément du widget web
- Tests de charge formalisés