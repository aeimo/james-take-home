from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

from app.database import init_db
from app.routes import datasets

# Initialize database
init_db()

# Create FastAPI app
app = FastAPI(
    title="Data Processing Web System",
    description="Asynchronous dataset processing and task tracking",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(datasets.router)

# Mount static files (web UI)
static_dir = Path(__file__).parent.parent / "web"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def root():
    """Redirect to UI."""
    return {
        "message": "Data Processing Web System",
        "api_docs": "/docs",
        "redoc": "/redoc",
        "ui": "/static/index.html",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
