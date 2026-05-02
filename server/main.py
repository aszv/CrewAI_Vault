import os
import datetime
from typing import List, Optional, Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from supabase import create_client, Client
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from dotenv import load_dotenv

# Load environment variables for service configuration
load_dotenv()

SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')

app = FastAPI(
    title="CrewAI Vault - Canonical Index Server",
    description="A centralized knowledge vault providing standardized vector search and consensus-based filtering."
)

# Initialize Supabase client for persistence
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Standardized Embedding Model (Canonical Ruler)
# Using gemini-embedding-001 with fixed 768 dimensions ensures consistent 
# vector coordinates across different LLM agents.
TARGET_EMBEDDING_MODEL = "models/gemini-embedding-001"
embeddings_model = GoogleGenerativeAIEmbeddings(
    model=TARGET_EMBEDDING_MODEL,
    google_api_key=GOOGLE_API_KEY,
    output_dimensionality=768
)

# ==========================================
# Schema Definitions
# ==========================================

class QueryRequest(BaseModel):
    query: str
    threshold: float = 0.5
    match_count: int = 50

class SaveRequest(BaseModel):
    query: str
    report_content: str
    model_version: str
    agent_trace: Optional[Any] = None

class VoteRequest(BaseModel):
    voter_email: Optional[str] = None
    vote_type: str  # Options: 'upvote' or 'downvote'
    reason: Optional[str] = None

# ==========================================
# Core Utility Functions
# ==========================================

def get_canonical_embedding(text: str) -> List[float]:
    """Generates a standardized vector for a given string."""
    try:
        return embeddings_model.embed_query(text)
    except Exception as e:
        print(f"Embedding Generation Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to vectorize input: {str(e)}")

# ==========================================
# API Endpoints
# ==========================================

@app.post("/vault/search", summary="Search the knowledge base using semantic similarity")
async def search_vault(req: QueryRequest):
    """
    Triggers a Supabase RPC 'match_vault_records' to perform vector search.
    Returns results ordered by similarity and community consensus (votes).
    """
    try:
        query_vector = get_canonical_embedding(req.query)
        
        res = supabase.rpc("match_vault_records", {
            "query_embedding": query_vector,
            "match_threshold": req.threshold,
            "match_count": req.match_count
        }).execute()
        
        return {"hit": True, "results": res.data} if res.data else {"hit": False, "results": []}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search operation failed: {str(e)}")

@app.post("/vault/save", summary="Persist a new agent-generated report to the vault")
async def save_to_vault(req: SaveRequest):
    """Saves report content and its vector representation for future retrieval."""
    try:
        query_vector = get_canonical_embedding(req.query)
        data = {
            "query_text": req.query,
            "response_content": req.report_content,
            "query_vector": query_vector,
            "metadata": {
                "content_model": req.model_version,
                "trace": req.agent_trace,
                "indexing_model": TARGET_EMBEDDING_MODEL,
                "created_at": datetime.datetime.now().isoformat()
            },
            "status": "pending"
        }
        res = supabase.table("vault_records").insert(data).execute()
        return {"status": "success", "id": res.data[0]['id']}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Storage operation failed: {str(e)}")

@app.post("/vault/vote/{record_id}", summary="Cast a vote to validate or dispute a record")
async def vote_record(record_id: str, req: VoteRequest):
    """Records community feedback to refine the ranking of search results."""
    try:
        vote_data = {
            "record_id": record_id,
            "voter_email": req.voter_email,
            "vote_type": req.vote_type,
            "reason": req.reason
        }
        supabase.table("vault_votes").insert(vote_data).execute()
        return {"status": "success", "message": "Vote recorded successfully."}
    except Exception as e:
        if "duplicate key" in str(e):
            raise HTTPException(status_code=400, detail="You have already voted on this record.")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/vault/reindex", summary="Maintenance: Re-calculate all vectors")
async def reindex_all():
    """Updates all query vectors if the canonical embedding model changes."""
    try:
        records = supabase.table("vault_records").select("id", "query_text").execute()
        for rec in records.data:
            new_vector = get_canonical_embedding(rec['query_text']) 
            supabase.table("vault_records").update({"query_vector": new_vector}).eq("id", rec['id']).execute()
        return {"message": f"Successfully re-indexed {len(records.data)} records."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)