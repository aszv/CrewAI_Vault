from sdk.tools.crewai_v import VaultSearchTool

def test_tool_output_format(mocker):
    from sdk.tools.crewai_v import VaultSearchTool
    
    mock_client = mocker.Mock()
    mock_client.search.return_value = [] # 模擬沒資料
    
    tool = VaultSearchTool(client=mock_client)
    output_empty = tool._run("unknown")
    
    # 修改這裡，符合你實際程式碼的回傳值
    expected_msg = "No verified reports found in the knowledge vault for this query."
    assert output_empty == expected_msg