"""
Celery application configuration
"""
from celery import Celery
from app.core.config import settings

# Create Celery app
celery_app = Celery(
    "griot",
    broker=settings.effective_celery_broker_url,
    backend=settings.effective_celery_result_backend,
    include=[
        "app.workers.search_worker",
        "app.workers.crawl_worker",
        "app.workers.lead_worker",
    ]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Task routing (optional - for future use)
celery_app.conf.task_routes = {
    "app.workers.search_worker.execute_search": {"queue": "search"},
    "app.workers.crawl_worker.crawl_url": {"queue": "crawl"},
    "app.workers.crawl_worker.crawl_search_urls": {"queue": "crawl"},
}
