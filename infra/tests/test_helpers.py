import pytest
from unittest.mock import AsyncMock

@pytest.mark.asyncio
async def test_submit_job_queuing(reset_orchestrator, mocker):
    reset_orchestrator.idle_workers.clear()
    reset_orchestrator.workers_per_hash = 3
    
    md5_test = "abcdef123456"
    
    mocker.patch('helpers.notify_clients', new_callable=AsyncMock)
    
    from helpers import submit_job, get_formatted_queue
    result = await submit_job(md5_test)
    
    assert result == {"queued": True}
    assert md5_test in reset_orchestrator.job_queue
    queue_format = get_formatted_queue()
    assert len(queue_format) == 1
    assert queue_format[0]["md5"] == md5_test