# AutoCare AI Voice Agent — Imran Codes
Fictional garage; synthetic data only. Starter code for seven videos. No real customers, payments, or real vehicle repairs.

## What is included
- `cx/agent_instructions.md`: copy/paste agent prompts for episodes 1–3.
- `cx/*.py`: inline tools and callback examples (paste separately into Studio; not regular local Python modules).
- `cx/knowledge.txt`: fictional FAQ for a Cloud Storage data store if desired.
- `backend/`: FastAPI, deterministic validation, memory store for local tests and Firestore adapter.
- `cx/openapi.yaml`: OpenAPI 3.0 tool schema. Replace server URL and configure service-agent ID token in Studio.
- `evaluations/test_matrix.csv`: test design worksheet (not a native CX import file). Create cases manually in CX Studio.
- `tests/`, `.github/workflows/ci.yml`: local and GitHub test automation.

## Episodes
1. Create a dedicated GCP project, link billing, set budget alerts. Enable CES and Contact Center AI Insights APIs. Open CX Agent Studio, choose eu multi-region, create app and configure voice, default language, London time zone, short responses and interruptions. Use single-agent instructions.
2. Add Booking, Knowledge, Repair and Escalation child agents. Paste relevant instructions. Create the mock Python tools with exact function names. Define the selected_service string variable and try remember_service; attach to Booking Agent and reference in its instructions. Add optional Cloud Storage data store using knowledge.txt. Test text, microphone and traces. Mock tool does not really book.
3. Run local backend, test API, create Firestore, deploy private Cloud Run, configure OpenAPI and replace mock references. Verify successful fresh synthetic booking in Firestore.
4. Enable native prompt guard/safety/rules, use business policies, add scoped before-tool callback if needed, test redaction. Check tool name and payload nesting from trace and adapt callback. Both callback and backend checks are defense-in-depth; confirmed comes from the model, not an independent evidence of user consent.
5. Create scenario, golden and simulation evaluations. Use tool fakes for write operations; run separate E2E against disposable data. Save a successful golden conversation in Preview; inspect expectations. Deliberately alter a draft and compare before/after. Reset disposable slots before repeating live E2E.
6. Show simulator traces; deployed conversation analytics require logging enabled before deploying a version. Inspect Cloud Run request logs and Firestore. Deploy version to virtual GTP channel and test browser WebRTC in EU multi-region.
7. Export actual application YAML from CX Studio. Review for project IDs, sensitive data, secrets; commit only safe config. Run CI tests, plan a version promotion gate and rollback, clean up channel and project.

## Web chat UI (connects to CX Agent Studio)
`backend/chat.py` proxies `POST /chat` to the CES `runSession` API; `backend/static/index.html` is served at `/`.
```bash
gcloud auth application-default login
export CES_PROJECT=autocare-ai-518714 CES_LOCATION=us CES_APP_ID=<app-id-from-Studio-URL>
uvicorn backend.main:app --reload --port 8000   # open http://127.0.0.1:8000/
```
On Cloud Run, the service account needs the `ces.sessions.runSession` permission.

## Run locally (Python 3.12)
```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m unittest discover -s tests -v
uvicorn backend.main:app --reload --port 8000
```
Open http://127.0.0.1:8000/docs. MemoryStore uses no external database, resets at restart, and is only for local tests. Use a future weekday, not a hardcoded historical date.

```bash
DATE=$(python -c 'from datetime import date,timedelta; d=date.today()+timedelta(days=1); print(d+timedelta(days=(7-d.weekday())%7))')
curl "http://127.0.0.1:8000/availability?service=mot&appointment_date=$DATE"
curl -X POST http://127.0.0.1:8000/bookings -H 'Content-Type: application/json' -H 'X-Session: local-demo' -d "{\"service\":\"mot\",\"appointment_date\":\"$DATE\",\"appointment_time\":\"10:30\",\"registration\":\"AB71 XYZ\",\"customer_name\":\"Demo Customer\",\"confirmed\":true}"
```

## Google Cloud (Episode 3)
First create a Firestore Standard Native mode default database in the dedicated demo project, with restrictive rules, choosing a suitable European location (e.g. europe-west1 if offered); the location is not easily changed later. The Cloud Run service account needs only Firestore data access. Source-deploy permissions also require applicable Cloud Build and Artifact Registry permissions; follow any setup prompts and official docs, not blanket Owner grants.

```bash
export PROJECT_ID=YOUR_UNIQUE_PROJECT_ID
export REGION=europe-west1
gcloud auth login
gcloud config set project "$PROJECT_ID"
gcloud services enable ces.googleapis.com contactcenterinsights.googleapis.com run.googleapis.com firestore.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
gcloud iam service-accounts create autocare-runtime
export SA="autocare-runtime@$PROJECT_ID.iam.gserviceaccount.com"
gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$SA" --role=roles/datastore.user
gcloud run deploy autocare-api --source . --region "$REGION" --service-account "$SA" --no-allow-unauthenticated --set-env-vars BOOKING_STORE=firestore,BOOKING_COLLECTION=demo_bookings
gcloud run services describe autocare-api --region "$REGION" --format='value(status.url)'
```
The official same-project CES service-agent ID token flow may require no additional invoker binding. If needed, scope the Cloud Run Invoker role to the dedicated service, not the project:
```bash
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')
gcloud run services add-iam-policy-binding autocare-api --region "$REGION" --member="serviceAccount:service-$PROJECT_NUMBER@gcp-sa-ces.iam.gserviceaccount.com" --role=roles/run.invoker
```
Do not make the API public. For an authorized developer test, use Cloud Run's authenticated proxy or an identity token with the caller granted run.invoker. Create OpenAPI tools in CX Agent Studio using provided schema and service agent ID token. Verify actual operation names through tool tests and trace. Confirm runtime injects X-Session. Use synthetic data only.

## Limitations and production extensions
- Fictional single bay, fixed time slots, modern UK registration format only; no true garage scheduling or service-duration logic.
- Session header is not user authentication. The repair lookup checks two demo identifiers and is not adequate for real repair data. Production needs verified user authorization and independent consent capture, ideally a server-controlled confirmation challenge; model-supplied confirmed is just a safety signal.
- In local tests the memory lock demonstrates concurrency and replay; Firestore adapter needs an emulator or deployed integration tests to verify transaction behavior.
- No actual human transfer; no API keys or live payments. No guarantee CX guardrails stop every attack.
- OpenAPI schema and CX callbacks need live console import and test; exact generated tool names and input structure may vary. Use current editor template. No CX deployment has been provisioned by this kit.
- A booking is a real database record only after a successful write to the configured store. In production add cancellation/rescheduling, durable idempotency records, rate limits, incident handling, data retention, authentication, monitoring and a separate evaluation sandbox.
- Do not run evaluations with real writes or expose demo endpoints to real customers.
