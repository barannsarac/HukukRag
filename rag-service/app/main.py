from fastapi import FastAPI

from app.api import routes_ask, routes_health

app = FastAPI(title="HukukRag RAG Servisi", version="0.1.0")

app.include_router(routes_health.router)
app.include_router(routes_ask.router)
