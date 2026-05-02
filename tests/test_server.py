from fastapi.testclient import TestClient
from server.main import app
import pytest

client = TestClient(app)

# tests/test_server.py
def test_search_endpoint_with_mock(mocker):
    from server.main import app
    from fastapi.testclient import TestClient
    client = TestClient(app)

    # 模擬 Supabase RPC
    mock_rpc = mocker.patch("server.main.supabase.rpc")
    mock_rpc.return_value.execute.return_value.data = [
        {"id": "1", "query_text": "test", "response_content": "content", "upvote_count": 5}
    ]

    response = client.post("/vault/search", json={"query": "test"})

    assert response.status_code == 200
    
    # 修正點：根據 main.py 的 Return 格式，先拿 "results" 鍵
    json_data = response.json()
    assert json_data["hit"] is True
    assert json_data["results"][0]["upvote_count"] == 5