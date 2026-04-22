import asyncio
import docker
import math
import os
import string
import redis
import json
import time
import random
import hashlib
from datetime import datetime

from config import (
    SERVICE_NAME, IMAGE_NAME, SWARM_NETWORK, MASTER_URI,
    REDIS_HOST, REDIS_PORT, WORKERS_PER_HASH,
)


class Orchestrator:
    def __init__(self):
        self.docker_client = docker.from_env()
        self.redis_client = None
        self.connect_redis()

        self.connected_workers = set()
        self.connected_clients = set()

        self.job_queue = []
        self.active_jobs = {}  # hash -> {"workers": set, "pending": int}
        self.idle_workers = set()
        self.worker_job_map = {}  # ws id -> hash (reverse lookup)

        self.charset = (
            string.ascii_lowercase + string.ascii_uppercase + string.digits
        )
        self.base = len(self.charset)  # 62

        self.workers_per_hash = WORKERS_PER_HASH
        cpu_count = os.cpu_count() or 4
        self.max_workers = max(
            self.workers_per_hash,
            (cpu_count // self.workers_per_hash) * self.workers_per_hash
        )
        self.max_parallel_jobs = (
            self.max_workers // self.workers_per_hash
        )
        print(f"[CONFIG] CPU cores: {cpu_count}, "
              f"max_workers: {self.max_workers}, "
              f"workers_per_hash: {self.workers_per_hash}, "
              f"max_parallel_jobs: {self.max_parallel_jobs}")

        self.auto_task = None

    @property
    def is_working(self):
        return len(self.active_jobs) > 0

    def connect_redis(self):
        print(f"[REDIS] Tentative de connexion a {REDIS_HOST}...")
        for i in range(5):
            try:
                client = redis.Redis(
                    host=REDIS_HOST, port=REDIS_PORT,
                    decode_responses=True
                )
                client.ping()
                print("[REDIS] Connecte avec succes !")
                self.redis_client = client
                return
            except Exception as e:
                print(f"[REDIS] Essai {i+1}/5 echoue ({e})... "
                      f"On attend 2s.")
                time.sleep(2)
        print("[REDIS] ABANDON. Le systeme fonctionnera sans cache.")

    def generate_random_challenge(self):
        clear = ''.join(random.choice(self.charset) for _ in range(4))
        md5 = hashlib.md5(clear.encode()).hexdigest()
        return clear, md5

    def index_to_sequence(self, index, length):
        """Convert a numeric index to a character sequence."""
        result = []
        for _ in range(length):
            result.append(self.charset[index % self.base])
            index //= self.base
        return "".join(reversed(result))

    def compute_ranges(self, num_workers):
        """Split full 4-char search space into num_workers equal chunks.
        Returns the list of (start, end) tuples."""
        total = self.base ** 4  # 14,776,336
        chunk = math.ceil(total / num_workers)
        ranges = []
        for i in range(num_workers):
            start = i * chunk
            end = min((i + 1) * chunk - 1, total - 1)
            ranges.append((
                self.index_to_sequence(start, 4),
                self.index_to_sequence(end, 4),
            ))
        print(f"[MASTER] {total:,} combinaisons, {num_workers} workers, "
              f"{chunk:,} par worker")
        return ranges

    def _remove_service_sync(self):
        try:
            services = self.docker_client.services.list(
                filters={"name": SERVICE_NAME}
            )
            for service in services:
                service.remove()
        except Exception:
            pass

    async def remove_service(self):
        await asyncio.to_thread(self._remove_service_sync)

    def _create_service_sync(self, replicas=None):
        if replicas is None:
            replicas = self.max_workers
        service_mode = docker.types.ServiceMode(
            mode="replicated", replicas=replicas
        )
        resources = docker.types.Resources(
            mem_reservation=20 * 1024 * 1024
        )
        self.docker_client.services.create(
            image=IMAGE_NAME,
            name=SERVICE_NAME,
            networks=[SWARM_NETWORK],
            command=["./hash_extractor", "s", MASTER_URI],
            mode=service_mode,
            resources=resources
        )
        print(f"[DOCKER] Service {SERVICE_NAME} cree "
              f"({replicas} replicas).")

    def _scale_to_zero_sync(self):
        try:
            services = self.docker_client.services.list(
                filters={"name": SERVICE_NAME}
            )
            if services:
                services[0].scale(0)
                print("[DOCKER] Service scale -> 0")
        except Exception as e:
            print(f"[DOCKER] Erreur scale to 0: {e}")

    def _ensure_service_sync(self):
        try:
            services = self.docker_client.services.list(
                filters={"name": SERVICE_NAME}
            )
            if services:
                service = services[0]
                current = service.attrs[
                    'Spec']['Mode']['Replicated']['Replicas']
                if current < self.max_workers:
                    service.scale(self.max_workers)
                    print(f"[DOCKER] Service scale "
                          f"{current} -> {self.max_workers}")
                return True
        except Exception as e:
            print(f"[DOCKER] Erreur ensure_service: {e}")
        return False

    async def start_job(self, hash_md5):
        """Start cracking a hash. Returns cached result or None."""
        if self.redis_client:
            try:
                cached = self.redis_client.hget(
                    "cracked_hashes", hash_md5
                )
                if cached:
                    return json.loads(cached)
            except Exception:
                pass

        if hash_md5 in self.active_jobs:
            return None

        print(f"[MASTER] Demarrage du job pour : {hash_md5}")

        try:
            await asyncio.to_thread(self._ensure_service_sync)
        except Exception as e:
            print(f"[DOCKER] Erreur scaling service: {e}")

        # Wait for enough idle workers
        for _ in range(30):
            if len(self.idle_workers) >= self.workers_per_hash:
                break
            print(f"[MASTER] En attente de workers... "
                  f"({len(self.idle_workers)}/{self.workers_per_hash})")
            await asyncio.sleep(0.1)

        if len(self.idle_workers) < self.workers_per_hash:
            print("[MASTER] Pas assez de workers, mise en file.")
            return None

        workers = []
        for _ in range(self.workers_per_hash):
            ws = self.idle_workers.pop()
            workers.append(ws)

        ranges = self.compute_ranges(len(workers))
        self.active_jobs[hash_md5] = {
            "workers": set(workers),
            "pending": len(workers),
        }
        for ws in workers:
            self.worker_job_map[id(ws)] = hash_md5

        await self._dispatch_to_workers(hash_md5, workers, ranges)
        return None

    async def _dispatch_to_workers(self, hash_md5, workers, ranges):
        """Send one chunk of the search space to each worker."""
        for i, ws in enumerate(workers):
            start, end = ranges[i]
            cmd = f"search {hash_md5} {start} {end}"
            print(f"[WORK] Worker {i} on {hash_md5[:8]}...: "
                  f"{start} -> {end}")
            try:
                await ws.send(cmd)
            except Exception as e:
                print(f"[WORK] Erreur envoi worker {i}: {e}")
                self.release_worker(ws)

    def release_worker(self, ws):
        """Remove a worker from its active job and return to idle."""
        wid = id(ws)
        hash_md5 = self.worker_job_map.pop(wid, None)
        if hash_md5 and hash_md5 in self.active_jobs:
            job = self.active_jobs[hash_md5]
            job["workers"].discard(ws)
            job["pending"] = max(0, job["pending"] - 1)
        if ws in self.connected_workers:
            self.idle_workers.add(ws)

    def release_job_workers(self, hash_md5):
        """Release all workers from a job back to idle."""
        if hash_md5 not in self.active_jobs:
            return
        job = self.active_jobs[hash_md5]
        for ws in list(job["workers"]):
            self.worker_job_map.pop(id(ws), None)
            if ws in self.connected_workers:
                self.idle_workers.add(ws)
        del self.active_jobs[hash_md5]

    async def stop_all_jobs(self):
        """Stop all active jobs and clear state."""
        print("[MASTER] Arret de tous les jobs.")
        for hash_md5 in list(self.active_jobs.keys()):
            self.release_job_workers(hash_md5)
        self.active_jobs.clear()
        self.worker_job_map.clear()
        from helpers import broadcast_workers
        await broadcast_workers("stop")

    def save_found_hash(self, hash_md5, solution):
        if not self.redis_client:
            return
        now = datetime.now().strftime("%Y/%m/%d %H:%M")
        payload = {"solution": solution, "date": now}
        try:
            self.redis_client.hset(
                "cracked_hashes", hash_md5, json.dumps(payload)
            )
            print(f"[REDIS] Sauvegarde : {hash_md5} -> {solution}")
        except Exception as e:
            print(f"[REDIS] Erreur d'ecriture : {e}")

    def get_job_for_worker(self, ws):
        """Find which hash a worker is assigned to."""
        return self.worker_job_map.get(id(ws))


orchestrator = Orchestrator()
