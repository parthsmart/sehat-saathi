# Sehat Saathi (सेहत साथी)

**AI-powered healthcare navigator and medical cost optimiser for Tier 2 and Tier 3 India.**

A family in Gorakhpur is told their father needs cataract surgery. They don't know which hospital to trust, what it will really cost, or what the quotation leaves out. Sehat Saathi answers those three questions in plain English or Hindi, on the web or on an Android phone.

- **Find the right care:** describe a problem in your own words and get the right specialist, nearby hospitals and doctors filtered by fee and the day they see patients, plus emergency mode.
- **Know the real cost before you go:** an ML estimate with a range and confidence, the whole journey (tests, medicines, follow-ups, travel and stay), and a hospital comparison ranked by your priorities.
- **Don't get surprised by the bill:** scan a quotation to see what is included, what will cost extra and which warning signs to watch for, plus the questions to ask before paying an advance.

> **What is real and what is not.** Hospitals, clinics and labs are **real places from OpenStreetMap**: their names, locations and, where mapped, phone, beds and 24×7 emergency. Government **PM-JAY package rates are official** (HBP 2022). Hospital-specific prices, most doctor details and waiting times are unavailable in our data, so the app shows **model estimates and sample profiles, labelled as such**, and invents no star ratings for real hospitals. The assistant gives guidance, never a diagnosis.

## Data sources

| Data | Source | Real? |
|---|---|---|
| Hospitals, clinics, diagnostic labs (name, location, phone, beds, emergency) | [OpenStreetMap](https://www.openstreetmap.org/copyright) via Overpass and the [HOT India extract](https://data.humdata.org/dataset/hotosm_ind_health_facilities) dated 2026-10-09 for 32 cities, snapshot in `backend/app/data/osm_facilities.json` (refresh: `python -m scripts.fetch_osm`) | Yes. © OpenStreetMap contributors, ODbL |
| PM-JAY empanelment | [Kerala SHA public hospitals](https://sha.kerala.gov.in/?page_id=479&lang=en), accessed 2026-12-21, raw page in `backend/app/data/kerala-2026-12-21.html.txt` | 2 verified within 114 m using the [Kerala institution register](https://health.kerala.gov.in/assets/backend/uploads/Galleryitem/1774070640719916785.pdf). 25 unmatched. Existing acceptance filters are estimates only. |
| CGHS | [CGHS circular, 3 October 2025, Annexure I B and C](https://cdnbbsr.s3waas.gov.in/s35679fb79d04e9ed91e292858c54df4e8/uploads/2026/05/202605131840017647.pdf#page=161) | 936 references covering nine investigations and procedures in 104 cities, semi-private entitlement, not cash quotes |
| Government PM-JAY package rates by city tier, with implant allowances | Ayushman Bharat PM-JAY Health Benefit Package 2022 master list ([State Health Agency copy](https://www.sachis.in/assets/HBP-2022.pdf)), in `backend/app/data/reference.py` | Yes, 15 procedures |
| Faculty directory | [SGPGIMS Cardiology](https://www.sgpgims.org.in/Departments/Cardiology/Cardiology_index.html), checked 2026-12-21 | Eight listings including seven from the [JIPMER 2025–26 faculty list](https://jipmer.edu.in/sites/default/files/JIPMER-Annual-Report-2025-2026-English.pdf#page=79), separate from samples. No inferred fee or schedule. Generated records use anonymous sample labels, including when an older database contains generated names. |
| Triage v4 | 117 additional training phrases across 18 specialties and a new 42-row holdout | Synthetic language examples, no clinical validation |
| Request parsing and assistant | 50 more requests across 36 added cities and 12 more bilingual evaluation inputs | Offline examples. Topic accuracy including correct abstentions rose from 101/112 to 102/112 (Hindi 53/56, Hinglish 49/56). |
| Cost model v6 | 344,656 simulated bills, compared with PM-JAY and CGHS tariffs | Estimates only. Official tariffs are external comparisons. |
| 36 additional city centres | [GeoNames](https://download.geonames.org/export/dump/cities15000.zip), CC BY 4.0, accessed 2026-12-21. Individual links and HRA tiers in `reference.py` | Approximate centres. Bhubaneswar and Cuttack share 17 OSM IDs in their 15 km searches. |
| City coordinates and tiers | Belagavi and Davanagere use [HRA categories](https://www.ugc.gov.in/pdfnews/3274906_HRA-circular.pdf#page=4), [OSM Wiki](https://wiki.openstreetmap.org/wiki/Belgaum) and [Davanagere Smart City](https://dvg.karnatakasmartcity.in/about-davanagere/?lang=en), checked 2026-12-21 | City centres are approximate |
| "Near me" results outside our cities | Live OpenStreetMap lookup around the user's location (`/api/facilities/live`), cached for a day | Yes, but no prices or doctors |
| Generic medicine prices (181 of 185 medicines and strengths) | Official Jan Aushadhi MRP list ([janaushadhi.gov.in](https://janaushadhi.gov.in/product-portfolio/product-mrp-list)), with drug code and pack size, in `backend/app/data/medicines.py` | Yes. The 159 additions have no sourced brand price, so the app shows no brand price or saving for them. The other 26 brand prices and 4 generics are labelled "estimate" |
| Hospital package prices, sample doctors, fees, OPD days and waiting times | Generated for demonstration | Estimates and samples |
| Bills the cost model trains on | Simulated from the above | No |

The legacy PM-JAY filter assumes government hospitals accept PM-JAY. Verify participation on the official portal before relying on it. Where OpenStreetMap has fewer than 6 hospitals in a city, the app adds facilities named "(sample)".

---

## What's inside

| Feature | Page | What it does |
|---|---|---|
| AI assistant | `/assistant` | Free-text symptoms in English, Hindi or Hinglish → urgency, specialist and suggested tests. Red-flag emergency check runs first, without AI. |
| Cost estimator | `/estimate` | P10, P50 and P90 cost for a procedure by city tier, hospital type, room, age and comorbidity. Itemised, with likely extra costs and a confidence level. |
| Find care | `/discover` | Map and list of hospitals with specialty, treatment, distance, PM-JAY, NABH and 24×7 filters. **Use my location** works anywhere in India: inside our cities it uses the database; elsewhere it looks up real hospitals and clinics around you live on OpenStreetMap. **Doctors mode** adds fee, day available, language and experience filters. |
| Compare hospitals | `/compare` | Ranks hospitals by your weights for cost, distance, rating and accreditation, and explains each score. |
| Journey planner | `/journey` | Adds up the whole treatment journey for each hospital, not just the package price: consultation, tests, procedure, medicines, follow-ups, travel, stay and attendant food. |
| Quotation checker | `/quote` | Scan or paste a hospital quotation → included, unclear and excluded items, a realistic total, **warning signs**, and questions to ask in EN or HI. |
| Report summary | `/reports` | Scan or paste a lab report → plain-language summary with each value marked normal, low or high, plus questions for the doctor. |
| My plans | `/plans` | Treatment budgets, expense tracking and reminders. |
| Profile | `/profile` | Consent-gated health profile that can be deleted in one click. |
| Admin | `/admin` | Data overview, model metrics and retraining (separate role). |
| Android app | `frontend/android` | The same app packaged with Capacitor 7. See [ANDROID.md](ANDROID.md). |

## How the AI works, and why you can trust it

**1. Our own ML model sets the prices, not a chatbot.**
Three `HistGradientBoostingRegressor` quantile models (P10, P50 and P90) learn from 344,656 simulated bills across 9,638 distinct OSM facilities in 104 cities.
- **Holdout split** uses OSM IDs (70% train, 10% calibration, 20% test). Shared IDs in overlapping city searches stay together. Only training records fit the encoder.
- **Honest ranges:** the P10–P90 band is calibrated with conformalised quantile regression on the calibration hospitals, aiming for 80% of bills from unseen hospitals to land inside the range we show.
- **Outside check:** estimated prices are compared with 30 PM-JAY package and tier combinations and 36 CGHS procedure, tier and accreditation combinations. These tariffs are not patient bills.

Results on simulated bills from 1,928 held-out facilities. These figures do not measure performance on patient invoices. The earlier 68-city run used a different test sample and grouped by database row. Coverage is 1.5 percentage points below the 80% target. The range is an estimate, not a guaranteed spending limit.

| Metric | Sehat Saathi model | Simple baseline (one price per treatment) |
|---|---|---|
| Mean absolute percentage error | **13.6%** | 60.0% |
| Median absolute percentage error | **11.3%** | 18.8% |
| Mean absolute error | **₹4,973** | ₹11,986 |
| Bills inside the P10–P90 range | **78.5%** (target 80%) | – |
| Government estimate ÷ PM-JAY package (median) | 0.56× | – |
| Private estimate ÷ PM-JAY package (median) | 2.51× | – |
| Government estimate ÷ CGHS tariff (median) | 0.39× | – |
| Private estimate ÷ CGHS tariff (median) | 1.78× | – |

Permutation importance shows what drives the cost: the treatment first, then hospital type, reference rate, city tier and age. The admin page shows these numbers live.

**2. A trained symptom model picks the specialist, in English, Hindi and Hinglish.**
`backend/app/ml/triage_model.py` is a TF-IDF (character + word n-grams) logistic-regression classifier over 18 specialties. It learns from:
- the public [symptom_to_diagnosis](https://huggingface.co/datasets/gretelai/symptom_to_diagnosis) dataset (Apache-2.0), with each diagnosis mapped to a specialty;
- hand-written symptom phrases in English, Hindi and Hinglish;
- medical vocabulary lists.

It runs offline and powers the assistant when no AI key is set. When the language models do answer, it cross-checks them: if their first choice is not in the model's top 3, the model's pick is added as a second opinion.

| Test set (never trained on) | Right first pick | In top 3 | Keyword-matching baseline |
|---|---|---|---|
| Blind set: 90 EN/HI/Hinglish sentences written after the model was frozen | **87.8%** | 93.3% | 41.1% |
| New 54-row multilingual holdout, written before the 57 additional examples | **96.3%** | 100% | 72.2% |
| Third set, 42 prompts written before v4 training | **88.1%** | 92.9% | 54.8% |
| Hand-written set: 180 EN/HI/Hinglish sentences | **90.0%** | 97.2% | 51.7% |
| Public dataset test split (212) | **96.2%** | 100% | 36.3% |

V4 uses 3,155 training examples. The original 90-row score rose from 85.6%, the third set from 83.3%, and the development set fell from 91.1%. We checked aggregate holdout scores during model selection, so these are regression checks, not independent clinical validation.

Request understanding (treatment, city, budget from a sentence like "papa ka ghutna operation jaipur me, 2 lakh") is checked the same way: 65 original labelled requests (65 correct) and 50 new EN/HI/Hinglish requests (31 → 49 correct on all three fields), plus 50 city expansion cases (43 → 50 correct), in `tests/test_nlu.py`.

The model never decides an emergency: red-flag rules run first, and a test requires them to catch all 17 red-flag cases. `pytest` fails the build if blind-set accuracy drops below 75% (top 1) or 85% (top 3).

**3. Free language models check each other.**
Language models only read and classify text: symptoms, quotations and reports. They never set a price.
- Two free models (Gemini and Groq) read the same text in parallel, and our rule engine is a third voter.
- Every field is decided by vote. Anything a model "quotes" must actually appear in the text, or its vote is dropped.
- When the votes split, a judge model (OpenRouter, then NVIDIA) may only *pick* one of the existing answers.
- Any timeout, quota error or invalid answer counts as that model abstaining. With no keys at all, everything falls back to rules, so **the demo works offline**.

**4. Safety first.**
- Emergency red flags (chest pain, stroke signs, heavy bleeding and so on) are detected by keyword rules in English, Hindi and Hinglish, before any AI runs.
- Names, phone numbers and ID numbers are removed before any text leaves the server.
- Report values with known normal ranges are labelled by our rules, not by AI. A value the AI invents is dropped.
- Quotation warnings are deterministic and quote the exact line they are based on. They are reasons to ask questions, never an accusation.

**5. Scanning (OCR).**
Text-based PDFs are read on the server with no AI. Photos and scanned PDFs go to Gemini's vision model, with NVIDIA as a backup for photos. The text always lands in an editable box so the user can check it.

## Quick start

**Backend** (Python 3.12)
```powershell
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\uvicorn app.main:app --reload --port 8000
```
The first start builds the database from the OpenStreetMap snapshot (104 cities, 9,655 selected OSM records (9,638 distinct OSM IDs)) and the official PM-JAY rates, adds sample doctor profiles and estimated prices, in about 30–60 seconds. The cost model ships ready-trained; after changing it or the city data, run `python -m scripts.bundle_cost_model` from `backend/`. API docs are at http://localhost:8000/docs.

**AI keys (optional, all free):** add any of `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` and `NVIDIA_API_KEY` to `backend/.env`. See `.env.example` for signup links. Without keys, the app uses its rule engines.

**Frontend** (Node 20+)
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:3000. If the API isn't on port 8000, set `NEXT_PUBLIC_API_URL` in `frontend/.env.local`.

**Tests**
```powershell
cd backend; .venv\Scripts\python -m pytest -q
cd frontend; npx tsc --noEmit; npm run lint
```

## Problem statement coverage

| Requirement | Where |
|---|---|
| A. AI assistant: natural language, multilingual, specialty routing, no diagnosis | `services/assistant.py`, `services/nlu.py`, `ml/triage.py` → `/assistant` |
| B. Cost estimator: itemised, location, hospital type and room aware, ranges, confidence, extra costs | `ml/cost_model.py` → `/estimate` |
| C. Location-aware discovery: map, filters, doctors | `routers/facilities.py` → `/discover` |
| D. Comparison and ranking with explanations | `services/ranking.py` → `/compare`, `services/journey.py` → `/journey` |
| E. Plans, budgets, expense tracking, reminders, consent-gated profile | `routers/plans.py` → `/plans`, `/profile` |
| F. Separate patient and admin interfaces | `routers/admin.py` → `/admin` |
| Bonus: report summaries, OCR, emergency mode, ML cost prediction, cost-saving tips, Android app | `/reports`, `/quote`, `/discover?emergency=1`, `/estimate`, `/journey`, `ANDROID.md` |

## Tech stack

```
frontend/  Next.js 15 (App Router), React 19, Tailwind v4, Leaflet + OpenStreetMap, Capacitor 7 (Android)
backend/   FastAPI, SQLAlchemy + SQLite, scikit-learn, pypdf, httpx
AI         Gemini, Groq, OpenRouter, NVIDIA (free tiers), cross-checked by vote, plus our own rule engines
```

## Known limits (before real-world use)

- **Data:** facilities and PM-JAY rates are real; hospital prices, doctors and the training bills are not. Real use needs hospital-published rates, an empanelment feed and real (anonymised) bill data. OpenStreetMap coverage is uneven, and some mapped places may have closed.
- **Auth:** there are no patient accounts. Each device keeps a random ID that its plans and profile are saved under, so clearing the browser loses them. Admin uses one shared passcode (`ADMIN_PASSCODE`, admin stays closed until it is set). Real use needs proper sign-in with roles (JWT, Supabase or similar).
- **Database:** SQLite with Python distance maths. Production would use Postgres + PostGIS.
- **Free AI tiers** have rate limits and may use prompts for training, which is why identifiers are scrubbed first.

## Demo

A 5-minute walkthrough for judges is in [docs/DEMO.md](docs/DEMO.md).
