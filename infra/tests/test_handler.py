import pytest
from unittest.mock import AsyncMock
from handler import handle_found

@pytest.mark.asyncio
async def test_handle_found_victory(reset_orchestrator, mocker):
    """Test le comportement lorsqu'un worker trouve la solution d'un hash"""
    mock_notify = mocker.patch('handler.notify_clients', new_callable=AsyncMock)
    mock_ws = AsyncMock()
    
    hash_val = "12345"
    solution = "secret"
    
    reset_orchestrator.active_jobs[hash_val] = {
        "workers": {mock_ws},
        "pending": 1
    }
    
    await handle_found(f"found {hash_val} {solution}")
    
    mock_ws.send.assert_called_with("stop")
    
    assert hash_val not in reset_orchestrator.active_jobs
    
    mock_notify.assert_any_call({
        "type": "result", "hash": hash_val, "solution": solution
    })
    
    reset_orchestrator.redis_client.hset.assert_called_once()