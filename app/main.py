from fastapi import FastAPI
from app.routes import auth
from app.routes import trade
from app.routes import binance
from app.routes import insights
from app.routes import users
from app.db.base import Base
from app.db.session import engine
import app.models
import app.db.models
from fastapi.staticfiles import StaticFiles
import os
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Envyloop AI",
    description="AI-powered trading analytics platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded files
os.makedirs("uploads/avatars", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.include_router(auth.router)
app.include_router(trade.router)
app.include_router(binance.router)
app.include_router(insights.router)
app.include_router(users.router)

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)