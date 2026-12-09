from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from online_backend.api.routes import search, case, health, analyze
from fastapi.middleware.cors import CORSMiddleware



app = FastAPI(
    title="Legal Precedent Search Engine",
    version="1.0",
)

# FIX (BUG 3): Corrected CORS origins.
# - Removed localhost:8000 (that's the backend port, not a frontend origin)
# - Added https:// for the Vercel production URL
# - Added local dev origins for frontend development
origins = [
    "https://grotiuslps.vercel.app",   # Production frontend (HTTPS required)
    "https://defeat-sessions-slip.ngrok-free.dev",   # Hosted ngrok backend
    "http://localhost:3000",            # Local dev frontend
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "running"}

app.include_router(search.router)
app.include_router(case.router)
app.include_router(health.router)
app.include_router(analyze.router)
