from __future__ import annotations
import queue, threading
from sqlalchemy import select
from .models import JobStatus, ProcessingJob


class JobRunner:
    def __init__(self, session_factory, pipeline):
        self.session_factory, self.pipeline = session_factory, pipeline
        self.queue = queue.Queue(); self.thread = None; self.stopping = threading.Event()
    def recover_interrupted(self):
        session = self.session_factory()
        try:
            jobs = session.scalars(select(ProcessingJob).where(ProcessingJob.status.in_([JobStatus.PARSING, JobStatus.GENERATING, JobStatus.VALIDATING]))).all()
            for job in jobs:
                job.status = JobStatus.FAILED; job.error_summary = "后台上次运行时任务中断，可以从最近安全步骤重试"
            session.commit()
        finally: session.close()
    def start(self):
        self.recover_interrupted()
        if self.thread and self.thread.is_alive(): return
        self.stopping.clear(); self.thread = threading.Thread(target=self._work, daemon=True, name="omedetou-processing") ; self.thread.start()
    def stop(self):
        self.stopping.set(); self.queue.put(None)
        if self.thread: self.thread.join(timeout=5)
    def enqueue(self, job_id: int): self.queue.put(job_id)
    def enqueue_queued(self):
        session = self.session_factory()
        try:
            for job_id in session.scalars(select(ProcessingJob.id).where(ProcessingJob.status == JobStatus.QUEUED)).all():
                self.enqueue(job_id)
        finally: session.close()
    def _work(self):
        while not self.stopping.is_set():
            job_id = self.queue.get()
            if job_id is None: break
            self.pipeline.run(job_id)
            self.queue.task_done()
