import asyncio
import json

from orchestrator import orchestrator
from config import SERVICE_NAME

async def notify_clients_raw(message):
    """Envoie la réponse brute (ex: 'found MD5 SOLUTION') à tous les clients/checkers"""
    if orchestrator.connected_clients:
        tasks = [ws.send(message) for ws in orchestrator.connected_clients]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

def get_formatted_queue():
    return [
        {"index": i, "md5": md5}
        for i, md5 in enumerate(orchestrator.job_queue)
    ]

async def prepare_stats_payload():
    workers_status = []
    for ws in orchestrator.connected_workers:
        hash_md5 = orchestrator.worker_job_map.get(id(ws))
        if hash_md5:
            workers_status.append({"status": "working", "hash": hash_md5[:8]})
        else:
            workers_status.append({"status": "idle"})

    return {
        "type": "stats",
        "workers": len(orchestrator.connected_workers),
        "workers_status": workers_status,
        "queue_len": len(orchestrator.job_queue),
        "queue_details": get_formatted_queue(),
        "active_hashes": list(orchestrator.active_jobs.keys()),
        "status": "Working" if orchestrator.is_working else "Inactive"
    }


async def notify_clients(message_dict):
    if orchestrator.connected_clients:
        json_msg = json.dumps(message_dict)
        tasks = [ws.send(json_msg) for ws in orchestrator.connected_clients]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)


async def broadcast_workers(message):
    if orchestrator.connected_workers:
        tasks = [
            ws.send(message) for ws in orchestrator.connected_workers
        ]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)


async def try_assign_queued_jobs():
    """Try to start queued jobs if idle workers are available."""
    while (
        orchestrator.job_queue
        and len(orchestrator.idle_workers) >= orchestrator.workers_per_hash
        and len(orchestrator.active_jobs) < orchestrator.max_parallel_jobs
    ):
        next_md5 = orchestrator.job_queue.pop(0)
        print(f"[QUEUE] Depilement : {next_md5}")
        await notify_clients({
            "type": "queue_update",
            "queue": get_formatted_queue()
        })

        cached = await orchestrator.start_job(next_md5)
        if cached:
            await notify_clients({
                "type": "result", "hash": next_md5,
                "solution": cached['solution'], "cached": True
            })
            await notify_clients_raw("found " + next_md5 + " " + cached['solution'])

        else:
            await notify_clients(await prepare_stats_payload())


    if not orchestrator.is_working and not orchestrator.job_queue:
        await notify_clients({"type": "status", "status": "Inactive"})


async def submit_job(md5):
    if orchestrator.redis_client:
        try:
            cached = orchestrator.redis_client.hget(
                "cracked_hashes", md5
            )
            if cached:
                data = json.loads(cached)
                return {"cached": True, "solution": data['solution']}
        except Exception:
            pass

    if md5 in orchestrator.active_jobs:
        return {"queued": False, "msg": "Already processing"}

    if (
        len(orchestrator.idle_workers) >= orchestrator.workers_per_hash
        and len(orchestrator.active_jobs) < orchestrator.max_parallel_jobs
    ):
        cached = await orchestrator.start_job(md5)
        if cached:
            return {"cached": True, "solution": cached['solution']}
        await notify_clients(await prepare_stats_payload())
        return None
    else:
        orchestrator.job_queue.append(md5)
        print(f"[QUEUE] Ajoute : {md5}")
        await notify_clients({
            "type": "queue_update",
            "queue": get_formatted_queue()
        })
        # Ensure workers are scaled up so they connect and pick up jobs
        await asyncio.to_thread(orchestrator._ensure_service_sync)
        return {"queued": True}


async def auto_generation_loop(interval):
    print(f"[AUTO] Demarrage (Intervalle: {interval}s)")
    try:
        while True:
            clear, md5 = orchestrator.generate_random_challenge()
            print(f"[AUTO] Genere : {clear} ({md5})")
            result = await submit_job(md5)
            if result and result.get("cached"):
                await notify_clients({
                    "type": "result", "hash": md5,
                    "solution": result['solution'], "cached": True
                })
            elif result and result.get("queued"):
                await notify_clients({
                    "type": "info",
                    "msg": f"Auto: {md5} (Mis en file)"
                })
            else:
                await notify_clients({
                    "type": "info",
                    "msg": f"Auto: {md5} (Demarre)"
                })
            await asyncio.sleep(interval)
    except asyncio.CancelledError:
        print("[AUTO] Arret")


async def set_auto_mode(interval):
    if orchestrator.auto_task:
        orchestrator.auto_task.cancel()
        try:
            await orchestrator.auto_task
        except asyncio.CancelledError:
            pass
    if interval > 0:
        orchestrator.auto_task = asyncio.create_task(
            auto_generation_loop(interval)
        )


def _ensure_pool_sync():
    try:
        services = orchestrator.docker_client.services.list(
            filters={"name": SERVICE_NAME}
        )
        if not services:
            return
        service = services[0]
        current = service.attrs[
            'Spec']['Mode']['Replicated']['Replicas']
        if current < orchestrator.max_workers:
            service.scale(orchestrator.max_workers)
            print(f"[SCALE] {current} -> "
                  f"{orchestrator.max_workers} replicas")
    except Exception:
        pass


async def monitor_scaling():
    while True:
        await asyncio.sleep(5)
        if orchestrator.connected_clients:
            await notify_clients(await prepare_stats_payload())

        if orchestrator.is_working or orchestrator.job_queue:
            await asyncio.to_thread(_ensure_pool_sync)
