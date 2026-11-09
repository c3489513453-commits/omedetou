"""Bounded hourly account cleanup with interruptible waits."""

import logging
import threading


logger = logging.getLogger(__name__)


class AccountDeletionRunner:
    def __init__(self, service, *, interval_seconds=3600, batch_size=100):
        if interval_seconds <= 0 or not 1 <= batch_size <= 1000:
            raise ValueError("Invalid deletion runner bounds")
        self.service = service
        self.interval_seconds = interval_seconds
        self.batch_size = batch_size
        self.cursor = None
        self.thread = None
        self.stopping = threading.Event()
        self._lifecycle = threading.Lock()

    def start(self):
        with self._lifecycle:
            if self.thread and self.thread.is_alive():
                return
            self.stopping.clear()
            self.thread = threading.Thread(target=self._work, daemon=True, name="omedetou-account-deletion")
            self.thread.start()

    def stop(self):
        with self._lifecycle:
            self.stopping.set()
            if self.thread:
                self.thread.join(timeout=5)

    def _work(self):
        while not self.stopping.is_set():
            try:
                result = self.service.finalize_due(
                    limit=self.batch_size, should_stop=self.stopping.is_set, cursor=self.cursor,
                )
                self.cursor = result.cursor
            except Exception:
                # Exception text may include SQL parameters or private mail paths.
                logger.warning("Account deletion pass failed; retry scheduled")
            if self.stopping.wait(self.interval_seconds):
                return
