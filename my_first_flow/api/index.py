from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Any
import sys
import os

# Ensure the package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from my_first_flow.main import PerfumeFlow

app = FastAPI(title="Nadia's Perfume Cart", description="Perfume recommendation flow")

class RecommendRequest(BaseModel):
    preferences: str
    budget: float
    occasion: str = "daily"
    max_results: int = 3
    language: str = "ar"

@app.get("/")
def root():
    return {"message": "Nadia's Perfume Cart API", "status": "ok"}

@app.post("/recommend")
def recommend(req: RecommendRequest) -> dict[str, Any]:
    try:
        result = PerfumeFlow().kickoff(inputs=req.model_dump())
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
