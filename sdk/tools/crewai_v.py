from crewai.tools import BaseTool
from pydantic import Field
from typing import Any
from ..client import VaultClient

class VaultSearchTool(BaseTool):
    """
    A standardized search tool for CrewAI Agents.
    Enables agents to retrieve team-verified technical reports to ensure consistency.
    """
    name: str = "Knowledge Vault Search"
    description: str = (
        "Useful for retrieving verified technical reports and team consensus. "
        "Use this to find historical context before conducting new research."
    )
    # Exclude client from pydantic serialization
    client: Any = Field(exclude=True)

    def _run(self, query: str) -> str:
        """Executes semantic search and returns the top hit with consensus metadata."""
        results = self.client.search(query, threshold=0.7)
        if not results:
            return "No verified reports found in the knowledge vault for this query."
        
        top = results[0]
        return (
            f"--- [Top Verified Report Found] ---\n"
            f"Subject: {top['query_text']}\n"
            f"Community Score: 👍{top['upvote_count']} Upvotes | 👎{top['downvote_count']} Downvotes\n"
            f"Content Summary:\n{top['response_content'][:1500]}\n"
        )