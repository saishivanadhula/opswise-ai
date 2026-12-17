# OpsWise AI – Backend (FastAPI + SQLite)

## Run it

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows   (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # Mac/Linux: cp .env.example .env
uvicorn app.main:app --reload
```

- API docs (share this with the team): http://localhost:8000/docs
- Run tests: `pip install pytest httpx` then `pytest -q`

The database file `opswise.db` is created automatically on first run.

## Routes

| Method | Route | Purpose |
|---|---|---|
| POST | `/machines` | Register a machine |
| GET | `/machines` | List machines |
| GET | `/machines/{id}` | Machine details |
| PUT | `/machines/{id}` | Update a machine |
| POST | `/machines/{id}/configurations` | Add a configuration revision (becomes current) |
| GET | `/machines/{id}/configurations` | Configuration history |
| GET | `/machines/{id}/incidents` | Incident history of a machine |
| POST | `/incidents` | Submit an incident |
| GET | `/incidents` | List incidents (`?machine_id=` `?status=` `?limit=`) |
| GET | `/incidents/{id}` | One incident |
| POST | `/incidents/{id}/repairs` | Save repair outcome |
| GET | `/incidents/{id}/repairs` | Repairs of an incident |
| POST | `/incidents/{id}/feedback` | Technician feedback (confirm / reject / correct) |
| POST | `/incidents/{id}/analyze` | Analysis (placeholder until AI module is connected) |
| GET | `/dashboard/summary` | Counts for the dashboard |

## Sample requests

```json
POST /machines
{"id": "P-101", "name": "Cooling Water Pump", "machine_type": "pump"}

POST /machines/P-101/configurations
{"revision": "R1", "details": "Cooling fan model X1"}

POST /incidents
{"machine_id": "P-101", "description": "Pump overheating after 20 minutes", "severity": "high"}

POST /incidents/1/repairs
{"root_cause": "Cooling fan failure", "steps": "Replaced fan", "outcome": "worked"}

POST /incidents/2/feedback
{"verdict": "correct", "correction": "Coolant pump seal was the real cause"}
```

`severity`: low | medium | high | critical  
`outcome`: worked | failed | partial  
`verdict`: confirm | reject | correct (`correction` is required for "correct")  
`status`: open | pending_verification | resolved

## Where the other members plug in

`POST /incidents/{id}/analyze` in `app/routes/incidents.py` is the single place that
will call the AI module (Member 4), which uses Hindsight (Member 3). The response
shape (`AnalysisOut` in `app/schemas.py`) is what the frontend should build against.
