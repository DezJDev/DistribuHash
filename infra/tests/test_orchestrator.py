import pytest
from orchestrator import orchestrator

def test_index_to_sequence(reset_orchestrator):
    """Test de la conversion d'index en séquence de caractères (base 62)"""
    seq = reset_orchestrator.index_to_sequence(0, 4)
    assert len(seq) == 4
    assert seq == "aaaa"

def test_compute_ranges(reset_orchestrator):
    """Test du découpage de l'espace de recherche pour les workers"""
    num_workers = 3
    ranges = reset_orchestrator.compute_ranges(num_workers)
    
    assert len(ranges) == num_workers
    assert ranges[0][0] == "aaaa"

@pytest.mark.asyncio
async def test_start_job_with_redis_cache(reset_orchestrator, mock_redis):
    """Vérifie que si le hash est en cache, il est retourné sans lancer de calcul"""
    mock_redis.hget.return_value = '{"solution": "test_solution", "date": "2024/01/01 12:00"}'
    
    test_hash = "098f6bcd4621d373cade4e832627b4f6"
    result = await reset_orchestrator.start_job(test_hash)
    
    assert result is not None
    assert result["solution"] == "test_solution"
    assert test_hash not in reset_orchestrator.active_jobs