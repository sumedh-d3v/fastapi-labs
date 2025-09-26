from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import PlainTextResponse
import asyncio
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import os
import uuid

app = FastAPI(title="FastAPI Background Task Demo")

# Cloud Run's writable path is /tmp
LOG_PATH = Path(os.getenv("LOG_PATH", "/tmp/app.log"))
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("app")
logger.setLevel(logging.INFO)
# Log to stdout (shows up in Cloud Run logs)
stream_handler = logging.StreamHandler()
stream_handler.setLevel(logging.INFO)
# Log to file (to prove background write works)
file_handler = RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=3)
file_handler.setLevel(logging.INFO)

fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
stream_handler.setFormatter(fmt)
file_handler.setFormatter(fmt)

logger.addHandler(stream_handler)
logger.addHandler(file_handler)


async def write_log_line(task_id: str):
    # Simulate some async work
    await asyncio.sleep(1.0)
    logger.info(f"Background task {task_id}: completed simulated work and wrote to {LOG_PATH}")


@app.get("/healthz", response_class=PlainTextResponse)
async def healthz():
    return "ok"


@app.post("/tasks", response_class=PlainTextResponse)
async def create_task(background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    logger.info(f"Received request to start background task {task_id}")
    background_tasks.add_task(asyncio.create_task, write_log_line(task_id))
    return f"started task {task_id}\n"


@app.get("/logs", response_class=PlainTextResponse)
async def get_logs():
    if not LOG_PATH.exists():
        return "(no log file yet — trigger /tasks first)\n"
    try:
        return LOG_PATH.read_text()[-4000:]  # return last ~4KB
    except Exception as e:
        return f"error reading log: {e}\n"
