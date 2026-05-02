import responses
from sdk.client import VaultClient

@responses.activate 
def test_vault_client_search():
    # 修正 Mock 的 json 結構，包含 "results" 鍵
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
    
    # 驗證
    assert isinstance(res, list) # SDK search 應該處理完字典後回傳裡面的 list
    assert len(res) == 1
    assert res[0]["id"] == "123"