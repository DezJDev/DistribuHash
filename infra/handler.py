import asyncio
import json

from orchestrator import orchestrator

from helpers import (
    notify_clients, notify_clients_raw, broadcast_workers,
    prepare_stats_payload, get_formatted_queue,
    submit_job, set_auto_mode, try_assign_queued_jobs,
)

async def handle_slave(websocket):
    orchestrator.connected_workers.add(websocket)
    orchestrator.idle_workers.add(websocket)
    await notify_clients(await prepare_stats_payload())
    await try_assign_queued_jobs()


async def handle_found(msg):
    parts = msg.split(" ")
    if len(parts) < 3:
        return
    found_hash, solution = parts[1], parts[2]

    if found_hash not in orchestrator.active_jobs:
        return

    job = orchestrator.active_jobs[found_hash]
    workers_to_stop = list(job["workers"])

    print(f"\n[VICTOIRE] {found_hash} -> {solution}\n")
    orchestrator.save_found_hash(found_hash, solution)

    for ws in workers_to_stop:
        try:
            await ws.send("stop")
        except Exception:
            pass

    orchestrator.release_job_workers(found_hash)

    await notify_clients({
        "type": "result", "hash": found_hash, "solution": solution
    })
    await notify_clients(await prepare_stats_payload())
    await notify_clients_raw(f"found {found_hash} {solution}")

    await try_assign_queued_jobs()

async def handle_notfound(websocket):
    hash_md5 = orchestrator.get_job_for_worker(websocket)
    if not hash_md5:
        return

    # Job already completed — ignore stale notfound
    if hash_md5 not in orchestrator.active_jobs:
        orchestrator.worker_job_map.pop(id(websocket), None)
        return

    # Job is still active — real notfound (range exhausted)
    orchestrator.release_worker(websocket)
    job = orchestrator.active_jobs.get(hash_md5)

    if job and job["pending"] <= 0:
        print(f"[ECHEC] Pas trouve pour {hash_md5}")
        orchestrator.release_job_workers(hash_md5)
        await notify_clients({
            "type": "not_found",
            "hash": hash_md5,
            "msg": "Aucune solution trouvee."
        })
        await notify_clients_raw(f"notfound {hash_md5}")
        await try_assign_queued_jobs()

async def handle_search_from_checker(websocket, msg):
    """Intercepte le 'search' du hash_checker et le lance dans l'orchestrateur"""
    orchestrator.connected_clients.add(websocket)
    parts = msg.split(" ")
    if len(parts) >= 2:
        md5 = parts[1]
        res = await submit_job(md5)
        if res and res.get("cached"):
            await websocket.send(f"found {md5} {res['solution']}")

async def handle_client(websocket):
    orchestrator.connected_clients.add(websocket)
    await websocket.send(json.dumps(
        {"type": "info", "msg": "Connecte"}
    ))
    await websocket.send(json.dumps(
        {"type": "queue_update", "queue": get_formatted_queue()}
    ))


async def handle_crack(websocket, msg):
    orchestrator.connected_clients.add(websocket)
    await set_auto_mode(0)
    md5 = msg.split(" ")[1]
    res = await submit_job(md5)
    if res and res.get("cached"):
        await websocket.send(json.dumps({
            "type": "result", "hash": md5,
            "solution": res['solution'], "cached": True
        }))
    elif res and res.get("queued"):
        await websocket.send(json.dumps(
            {"type": "info", "msg": f"Job {md5} mis en file"}
        ))


async def handle_mode(websocket, msg):
    orchestrator.connected_clients.add(websocket)
    intervals = {"mode_light": 10, "mode_medium": 5, "mode_heavy": 1}
    await set_auto_mode(intervals[msg])
    await websocket.send(json.dumps(
        {"type": "info", "msg": f"{msg} active"}
    ))


async def handle_stop_auto(websocket):
    await set_auto_mode(0)
    await websocket.send(json.dumps(
        {"type": "info", "msg": "Mode Auto arrete"}
    ))


async def handle_stop_all(websocket):
    orchestrator.connected_clients.add(websocket)
    await set_auto_mode(0)
    orchestrator.job_queue.clear()
    await orchestrator.stop_all_jobs()
    await asyncio.to_thread(orchestrator._scale_to_zero_sync)
    orchestrator.connected_workers.clear()
    orchestrator.idle_workers.clear()
    await notify_clients({"type": "status", "status": "Inactive"})
    await notify_clients({"type": "queue_update", "queue": []})


async def handle_history(websocket):
    orchestrator.connected_clients.add(websocket)
    if orchestrator.redis_client:
        data = orchestrator.redis_client.hgetall("cracked_hashes")
        await websocket.send(json.dumps(
            {"type": "history", "data": data}
        ))


EXACT_HANDLERS = {
    "slave": lambda ws, _: handle_slave(ws),
    "client": lambda ws, _: handle_client(ws),
    "stop_auto": lambda ws, _: handle_stop_auto(ws),
    "stop_all": lambda ws, _: handle_stop_all(ws),
    "history": lambda ws, _: handle_history(ws),
    "mode_light": lambda ws, m: handle_mode(ws, m),
    "mode_medium": lambda ws, m: handle_mode(ws, m),
    "mode_heavy": lambda ws, m: handle_mode(ws, m),
}


async def dispatch(websocket, msg):
    if msg in EXACT_HANDLERS:
        await EXACT_HANDLERS[msg](websocket, msg)
    elif msg.startswith("found"):
        await handle_found(msg)
    elif msg.startswith("notfound"):
        await handle_notfound(websocket)
    elif msg.startswith("crack "):
        await handle_crack(websocket, msg)
    elif msg.startswith("search "): 
        await handle_search_from_checker(websocket, msg)


async def handler(websocket):
    try:
        async for message in websocket:
            await dispatch(websocket, message.strip())
    except Exception:
        pass
    finally:
        orchestrator.connected_workers.discard(websocket)
        orchestrator.idle_workers.discard(websocket)
        orchestrator.connected_clients.discard(websocket)
        # Clean up from active job if assigned
        hash_md5 = orchestrator.get_job_for_worker(websocket)
        if hash_md5:
            orchestrator.release_worker(websocket)
            job = orchestrator.active_jobs.get(hash_md5)
            if job and job["pending"] <= 0:
                orchestrator.release_job_workers(hash_md5)
                await notify_clients({
                    "type": "not_found",
                    "hash": hash_md5,
                    "msg": "Aucune solution trouvee (worker deconnecte)."
                })
                await try_assign_queued_jobs()
