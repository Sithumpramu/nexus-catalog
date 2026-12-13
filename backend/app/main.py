from fastapi import FastAPI
from sqlalchemy import text
from app.core.config import settings
from app.db.session import engine, base

from app.api.auth import router as auth_router
from app.api.products import router as product_router
from app.api.chat import router as chat_router
from app.api.users import router as user_router
from fastapi.middleware.cors import CORSMiddleware
from app.models import product, product_document, user  # Import models to ensure they are registered with SQLAlchemy

# Enable pgvector before creating tables that use the VECTOR type
with engine.begin() as connection:
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

# Automatically create database tables if they do not exist
base.metadata.create_all(bind=engine)

app = FastAPI(title="Nexus Catalog")

# Configure CORS origins
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
if settings.FRONTEND_URL:
    extra_origins = [
        url.strip().rstrip("/")
        for url in settings.FRONTEND_URL.split(",")
        if url.strip()
    ]
    origins.extend(extra_origins)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(product_router)
app.include_router(chat_router)
app.include_router(user_router)

@app.get("/")
def read_root():
    return {"message": "Welcome to Nexus Catalog API"}