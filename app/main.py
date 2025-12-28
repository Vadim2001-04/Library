from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import uvicorn

from . import models
from .database import engine, get_db
from .routers import auth, users, books, rentals, analytics
from .visualization import router as visualization_router

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Library Management System API",
    description="REST API for managing library operations with analytics",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(books.router)
app.include_router(rentals.router)
app.include_router(analytics.router)
app.include_router(visualization_router)

@app.get("/")
async def root():
    return {
        "message": "Welcome to Library Management System API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "auth": "/auth/login, /auth/register",
            "users": "/users/*",
            "books": "/books/*",
            "rentals": "/rentals/*",
            "analytics": "/analytics/*",
            "visualization": "/visualization/*"
        }
    }

@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    try:
        db.execute("SELECT 1")
        return {
            "status": "healthy",
            "database": "connected"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e)
        }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)