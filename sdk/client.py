import requests
from typing import List, Optional

class VaultClient:
    """
    Core Client SDK for interacting with the CrewAI Vault API.
    Handles networking, authentication, and multi-factor result sorting.
    """
    def __init__(self, api_url: str = "http://localhost:8000"):
        self.api_url = api_url.rstrip('/')

    def search(self, query: str, threshold: float = 0.7) -> List[dict]:
        """
        Queries the vault and applies secondary sorting:
        Primary: Similarity (Desc) | Secondary: Upvotes (Desc) | Tertiary: Downvotes (Asc)
        """
        try:
            resp = requests.post(f"{self.api_url}/vault/search", json={
                "query": query,
                "threshold": threshold,
                "match_count": 50
            })
            if resp.status_code == 200:
                data = resp.json()
                if data.get("hit"):
                    results = data.get("results", [])
                    # Consensus-aware sorting logic
                    results.sort(key=lambda x: (
                        x.get('similarity', 0), 
                        x.get('upvote_count', 0), 
                        -x.get('downvote_count', 0)
                    ), reverse=True)
                    return results
        except Exception as e:
            print(f"SDK Client Error (Search): {e}")
        return []

    def save(self, query: str, content: str, model: str = "gemini-2.5-flash", trace: dict = None):
        """Sends agent output to the vault for persistence."""
        payload = {
            "query": query,
            "report_content": content,
            "model_version": model,
            "agent_trace": trace
        }
        return requests.post(f"{self.api_url}/vault/save", json=payload)

    def vote(self, record_id: str, vote_type: str, email: str = None, reason: str = None):
        """Submits user feedback for a specific knowledge record."""
        payload = {"voter_email": email, "vote_type": vote_type, "reason": reason}
        return requests.post(f"{self.api_url}/vault/vote/{record_id}", json=payload)