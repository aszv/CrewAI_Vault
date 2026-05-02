from langchain.tools import Tool
from ..client import VaultClient

def create_langchain_vault_tool(client: VaultClient) -> Tool:
    """
    Wraps the VaultClient search functionality into a LangChain-compatible Tool.
    """
    return Tool(
        name="Team_Vault_Search",
        func=lambda q: client.search(q)[0]['response_content'] if client.search(q) else "No matching data in vault.",
        description="Search for historical data and team consensus within the organization's knowledge vault."
    )