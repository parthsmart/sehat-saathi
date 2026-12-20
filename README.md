# Sehat Saathi: AI healthcare navigator and medical cost optimiser

A hackathon prototype that helps patients in Tier 2 and Tier 3 Indian cities work out which specialist to see, find nearby care, compare hospitals, and estimate the full cost of treatment before they go.

```
frontend/  Next.js 15 + Tailwind v4 + Leaflet (OpenStreetMap)   → http://localhost:3000
backend/   FastAPI + SQLAlchemy + scikit-learn + Claude API     → http://localhost:8000/docs
```

## Quick start

**Backend**
```powershell
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\uvicorn app.main:app --reload --port 8000
```
On first start, the backend seeds a synthetic dataset into `healthnav.db` and trains the cost model into `artifacts/`, which takes roughly 10–30 seconds. Delete both to regenerate them.

**LLM (optional):** run `ant auth login`, or set `ANTHROPIC_API_KEY`. With `USE_LLM=false`, or when no credentials are found, the assistant and report summariser fall back to built-in rule engines, so the demo works offline.

**Frontend**
```powershell
cd frontend
npm install
npm run dev
```
Set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` if the API isn't on `http://localhost:8000`.

## How it maps to the problem statement

| Requirement | Where it lives |
|---|---|
| A. AI assistant (natural language, English and Hindi, specialty routing, no diagnosis) | `backend/app/services/assistant.py`, `ml/triage.py` · `/assistant` |
| B. Cost estimator (itemised, location / hospital type / room aware, ranges plus confidence, data source, extra costs) | `backend/app/ml/cost_model.py` · `/estimate` |
| C. Location-aware discovery with filters and a map | `routers/facilities.py` · `/discover` |
| D. Comparison, ranking by preference, and explanations | `services/ranking.py`, `routers/costs.py` · `/compare` |
| E. Plans, budgets, expense tracking, reminders, consent-gated profile | `routers/plans.py` · `/plans` |
| F. Separate patient and admin interfaces | `routers/admin.py` · `/admin` |
| Bonus: report summarisation, emergency discovery, ML cost prediction, cost-saving recommendations | `/reports`, `/discover?emergency=1`, `/estimate`, `/compare` |

## AI/ML components

1. **Cost prediction:** three `HistGradientBoostingRegressor` quantile models (P10, P50 and P90) trained on log bill amounts from about 30k synthetic patient bills. The features are procedure, hospital category, city tier, room type, NABH status, age band and comorbidity. Confidence combines the relative width of the P10–P90 interval with how much training data backs the procedure. Holdout error and interval coverage are saved to `artifacts/cost_model_metrics.json` and shown in the UI.
2. **Assistant:** a red-flag safety layer (English, Hindi and Hinglish keywords) always runs first, so emergency detection never depends on the LLM. Claude (`claude-opus-5-5`) then returns a strict JSON schema: reply, urgency, specialties from a fixed list, suggested tests from a fixed list of codes, and follow-up questions. A rule-based fallback takes over when the LLM is off or unreachable.
3. **Explainable ranking:** a weighted score over cost, distance, rating and NABH accreditation, using the user's own weights. Each result shows its score breakdown and the reasons in plain language.

## Responsible AI and privacy

- The assistant never diagnoses or prescribes. This is set in the system prompt, enforced by the schema, and stated in a disclaimer on every reply.
- Every cost is labelled indicative, and the data source is shown next to the estimate.
- All data is synthetic. Prices are modelled on the ranges in public PM-JAY and CGHS rate lists but are not real prices.
- The health profile is stored only with explicit consent and can be deleted in one click.

## Known shortcuts (replace before production)

- **Auth:** the `X-User-Id` and `X-Role: admin` headers are placeholders. Swap in Supabase Auth or JWT.
- **Database:** SQLite with Python haversine for distances. For Postgres, set `DATABASE_URL`, then use PostGIS `ST_DWithin` for geo queries.
- **OCR:** not built yet. Add Tesseract or a vision model to `services/reports.py`.
- **Mobile:** the web app is responsive and can be packaged as a PWA or wrapped with Capacitor.
