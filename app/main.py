"""App entry point. All three feature routers are already wired in, so nobody needs to
touch this file. Run:  uvicorn app.main:app --reload"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.intake.router import router as intake_router      # Person A
from app.ledger.router import router as ledger_router      # Person B
from app.messages.router import router as messages_router  # Person C
from app.shared import config, store


@asynccontextmanager
async def lifespan(app: FastAPI):
    store.init_db()
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="Wedding Gift Ledger", lifespan=lifespan)
app.include_router(intake_router)
app.include_router(ledger_router)
app.include_router(messages_router)
app.mount("/static", StaticFiles(directory=config.BASE_DIR / "static"), name="static")


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/static/index.html")


@app.get("/api/health")
def health():
    return {"ok": True}
