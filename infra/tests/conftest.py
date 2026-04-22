import pytest
from unittest.mock import MagicMock
import sys
import os
import docker
import redis

docker.from_env = MagicMock()
redis.Redis = MagicMock()

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from orchestrator import orchestrator

@pytest.fixture
def mock_redis():
    """Fournit un mock propre de Redis pour chaque test"""
    return MagicMock()

@pytest.fixture
def mock_docker():
    """Fournit un mock propre de Docker pour chaque test"""
    return MagicMock()

@pytest.fixture
def reset_orchestrator(mock_redis, mock_docker):
    """Réinitialise l'état du singleton orchestrator avant chaque test"""
    
    orchestrator.redis_client = mock_redis
    orchestrator.docker_client = mock_docker
    
    orchestrator.job_queue.clear()
    orchestrator.active_jobs.clear()
    orchestrator.idle_workers.clear()
    orchestrator.connected_workers.clear()
    orchestrator.connected_clients.clear()
    orchestrator.worker_job_map.clear()
    
    return orchestrator