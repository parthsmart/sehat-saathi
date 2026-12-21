import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import BRAND, settings
from .data.seed import seed
from .db import Base, SessionLocal, engine
from .ml import cost_model, triage_model
from .routers import admin, assistant, costs, facilities, factcheck, journey, medicines, plans, scan

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
        cost_model.get_model(db)  # loads, or trains on first run (~10–30 s)
    triage_model.get_model()  # symptom classifier: loads, or trains in a few seconds
    yield


app = FastAPI(title=f"{BRAND} — Smart Healthcare Navigator API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

for r in (facilities.router, costs.router, assistant.router, plans.router, admin.router, journey.router, scan.router,
          medicines.router, factcheck.router):
    app.include_router(r)


@app.get("/api/health")
def health():
    return {"status": "ok", "llm_enabled": settings.use_llm, "model": settings.llm_model}
