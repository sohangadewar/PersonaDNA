import os
from backend.ownership.routes import router as ownership_router
from fastapi import (
    FastAPI,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware

from backend.routes.linkedin import router as linkedin_router
from backend.services.verifier import verify_candidate


app = FastAPI(
    title="PersonaDNA API",
    version="1.0.0",
    description="AI-powered candidate verification and trust analysis API.",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://personadna-1.onrender.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



app.include_router(linkedin_router)
app.include_router(ownership_router)




@app.get("/")
async def root():
    return {
        "status": "online",
        "service": "PersonaDNA API",
        "version": "1.0.0",
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
    }


@app.post("/analyze")
async def analyze(
    resume: UploadFile = File(...),
    github_url: str = Form(""),
    linkedin_url: str = Form(""),
    linkedin_result: str = Form(""),
):
    return await verify_candidate(
        resume=resume,
        github_url=github_url,
        linkedin_url=linkedin_url,
        linkedin_result=linkedin_result,
    )