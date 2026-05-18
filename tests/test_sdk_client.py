import responses
from sdk.client import VaultClient

@responses.activate 
def test_vault_client_search():
    responses.add(
        responses.POST,
        "http://localhost:8000/vault/search",
        json={
            "hit": True, 
            "results": [{"id": "123", "query_text": "test"}]
        },
        status=200
    )

    client = VaultClient(api_url="http://localhost:8000")
    res = client.search("test")

    assert isinstance(res, list)
    assert len(res) == 1
    assert res[0]["id"] == "123"