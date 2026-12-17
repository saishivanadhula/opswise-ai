import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (makes sure the tables are registered)
from .database import Base, engine
from .routes import incidents, machines

Base.metadata.create_all(bind=engine)  # creates opswise.db and tables on first run

app = FastAPI(
    title="OpsWise AI Backend",
    description="APIs for machines, incidents, repairs and technician feedback.",
    version="0.1.0",
)

# Lets the React frontend (different port) call this API from the browser
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

app.include_router(machines.router)
app.include_router(incidents.router)


@app.get("/", tags=["Health"])
def health():
    return {"status": "ok", "service": "OpsWise AI backend"}
