# Agentis — Système multi-agents d'orientation clinique

Projet académique — Pr. Mohamed YOUSSFI  
Système multi-agents médical basé sur LangGraph, FastAPI, MCP et React.

---

## Architecture

```
Agentis/
├── backend/
│   ├── app/
│   │   ├── graph.py              # Graphe LangGraph
│   │   ├── state.py              # État partagé (MedicalState)
│   │   ├── api.py                # API FastAPI
│   │   ├── nodes/
│   │   │   ├── supervisor.py     # Supervisor (orchestration)
│   │   │   ├── diagnostic_agent.py  # Agent diagnostic (5 questions + synthèse)
│   │   │   ├── physician_review.py  # Revue médecin (Human-in-the-Loop)
│   │   │   └── report_agent.py   # Génération du rapport final
│   │   └── tools/
│   │       ├── patient_tools.py  # Tool ask_patient
│   │       └── mcp_client.py     # Tool recommend_interim_care (via MCP)
│   ├── tests/                    # Tests unitaires et d'intégration
│   ├── langgraph.json            # Configuration LangGraph Studio
│   └── requirements.txt
├── mcp_server/
│   └── server.py                 # Serveur MCP (recommend_care)
├── frontend-react/               # Interface React (Vite)
├── docker-compose.yml
└── README.md
```

### Workflow du graphe

```
START → Supervisor → DiagnosticAgent
          ├── Tool: ask_patient × 5  (Human-in-the-Loop patient)
          └── Tool: recommend_interim_care  (via MCP)
        → Supervisor → PhysicianReview  (Human-in-the-Loop médecin)
        → Supervisor → ReportAgent
        → Supervisor → END
```

---

## Prérequis

- Python 3.10+
- Node.js 18+
- Un compte DeepSeek (clé API)

---

## Installation

### 1. Cloner le projet

```bash
git clone <url-du-repo>
cd Agentis
```

### 2. Créer l'environnement virtuel Python

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac
```

### 3. Installer les dépendances backend

```bash
cd backend
pip install -r requirements.txt
cd ..
```

### 4. Configurer les variables d'environnement

Créer un fichier `.env` à la racine du projet :

```env
DEEPSEEK_API_KEY=votre_clé_api
DEEPSEEK_BASE_URL=https://api.deepseek.com
MCP_SERVER_URL=http://localhost:8001
```

### 5. Installer les dépendances frontend

```bash
cd frontend-react
npm install
cd ..
```

---

## Exécution

Lancer **3 terminaux** depuis la racine du projet.

### Terminal 1 — Serveur MCP

```bash
venv\Scripts\activate
python -m uvicorn mcp_server.server:app --port 8001
```

### Terminal 2 — Backend FastAPI

```bash
venv\Scripts\activate
cd backend
python -m uvicorn app.api:app --reload
```

### Terminal 3 — Frontend React

```bash
cd frontend-react
npm run dev
```

### Accès

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| API FastAPI | http://localhost:8000 |
| Documentation API | http://localhost:8000/docs |
| MCP Server | http://localhost:8001 |

---

## Exécution avec Docker

```bash
docker-compose up --build
```

| Service | URL |
|---|---|
| Frontend | http://localhost |
| API FastAPI | http://localhost:8000 |
| MCP Server | http://localhost:8001 |

---

## Tests

```bash
cd backend
python -m pytest tests/ -v
```

35 tests couvrant : supervisor, patient tools, MCP server, endpoints API.

---

## Endpoints API

| Méthode | Endpoint | Description |
|---|---|---|
| POST | `/sessions/start` | Démarrer une session |
| POST | `/consultation/start` | Démarrer une consultation |
| POST | `/consultation/answer` | Soumettre une réponse patient |
| POST | `/consultation/resume` | Soumettre le traitement médecin |
| GET | `/consultation/{id}` | État d'une consultation |
| GET | `/consultation/{id}/report` | Rapport final |
| GET | `/consultations/pending` | Dossiers en attente médecin |

---

## LangGraph Studio

```bash
cd backend
langgraph dev
```

Le graphe `agentis` est accessible dans LangGraph Studio pour visualiser les transitions entre nœuds et tester les interruptions.

---

## Rapport technique

### Contexte et objectif

Agentis est un système multi-agents d'orientation clinique développé dans le cadre du cours de systèmes intelligents (Pr. Mohamed YOUSSFI). L'objectif est de simuler un processus de consultation médicale automatisée en combinant plusieurs agents IA spécialisés, un serveur MCP et une interface humain-dans-la-boucle.

### Architecture multi-agents

Le système repose sur un graphe LangGraph composé de quatre agents :

| Agent | Rôle |
|---|---|
| **Supervisor** | Orchestrateur central — route vers le bon agent selon l'état |
| **DiagnosticAgent** | Pose 5 questions au patient via `interrupt()`, génère la synthèse clinique, appelle le serveur MCP pour les soins provisoires |
| **PhysicianReview** | Présente le dossier au médecin via `interrupt()` et collecte son traitement |
| **ReportAgent** | Génère le rapport final d'orientation clinique |

### Choix techniques

- **LangGraph** : gestion du graphe d'agents et du Human-in-the-Loop via `interrupt()` / `Command(resume=)`
- **FastAPI** : API REST exposant 7 endpoints de consultation
- **MCP (Model Context Protocol)** : serveur indépendant exposant l'outil `recommend_interim_care`
- **DeepSeek LLM** : modèle de langage via l'API compatible OpenAI
- **React + Vite** : interface utilisateur pour le patient et le médecin
- **Docker** : containerisation complète (3 services orchestrés par docker-compose)

### Fonctionnalités implémentées

- Collecte structurée de 5 symptômes patient (Human-in-the-Loop #1)
- Génération automatique d'une synthèse clinique préliminaire
- Recommandation de soins provisoires via serveur MCP
- Validation du médecin avec saisie du traitement (Human-in-the-Loop #2)
- Génération du rapport final d'orientation clinique
- 35 tests unitaires et d'intégration (pytest)
- Visualisation du graphe dans LangGraph Studio

### Résultats

Le système réalise une consultation complète de bout en bout : de la saisie du cas patient jusqu'au rapport final validé par le médecin, en passant par deux points d'interruption humaine. Le graphe est entièrement observable dans LangGraph Studio avec visualisation des transitions entre nœuds et inspection de l'état à chaque étape.

---

## Avertissement

Ce système est un exercice académique.  
Il ne remplace pas une consultation médicale.
