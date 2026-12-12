"""Celery usa KeyDB (protocolo Redis) como broker independiente de Flask."""

import os
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

celery_app = Celery(
    "biblioteca_personal",
    broker=os.getenv("CELERY_BROKER_URL", "redis://127.0.0.1:6379/1"),
    include=["notifications.tareas"],
)
celery_app.conf.update(
    task_default_queue="correos",
    task_serializer="json",
    accept_content=["json"],
    task_ignore_result=True,
    broker_connection_retry_on_startup=True,
    worker_prefetch_multiplier=1,
)
