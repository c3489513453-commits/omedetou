from __future__ import annotations

import queue
import threading

from sqlalchemy import select

from .connection_jobs import ConnectionJobService
from .models import ConnectionGenerationJob


class ConnectionJobRunner:
    def __init__(self, session_factory, dify_client):
        self.session_factory = session_factory
        self.dify_client = dify_client
        self.queue = queue.Queue()
        self.thread = None
        self.stopping = threading.Event()

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.stopping.clear()
        self.thread = threading.Thread(target=self._work, daemon=True, name="omedetou-connections")
        self.thread.start()

    def stop(self):
        self.stopping.set()
        self.queue.put(None)
        if self.thread:
            self.thread.join(timeout=5)

    def enqueue(self, job_id: int):
        self.queue.put(job_id)

    def enqueue_queued(self):
        with self.session_factory() as session:
            job_ids = session.scalars(
                select(ConnectionGenerationJob.id).where(
                    ConnectionGenerationJob.status.in_(("queued", "generating"))
                )
            ).all()
        for job_id in job_ids:
            self.enqueue(job_id)

    def _work(self):
        while not self.stopping.is_set():
            signal = self.queue.get()
            if signal is None:
                break
            with self.session_factory() as session:
                ConnectionJobService(session, self.dify_client).run_next()
            self.queue.task_done()
