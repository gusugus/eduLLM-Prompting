import threading
import time
from typing import Callable
from src.database.repositories.retroalimentacion_repository import RetroalimentacionRepository
from src.config.logger import get_logger

logger = get_logger(__name__)


class RetroalimentacionBuffer:

    def __init__(
        self,
        repo_factory: Callable[[], RetroalimentacionRepository],
        batch_size: int = 20,
        flush_interval: int = 180,
        max_buffer: int = 100,
    ):
        self._lock = threading.Lock()
        self._buffer: list[dict] = []
        self._batch_size = batch_size
        self._flush_interval = flush_interval
        self._max_buffer = max_buffer
        self._repo_factory = repo_factory
        self._running = False
        self._thread: threading.Thread | None = None

    def add(self, entry: dict) -> None:
        should_flush = False
        with self._lock:
            if entry.get("interaction_id") and any(
                e.get("interaction_id") == entry["interaction_id"]
                for e in self._buffer
            ):
                logger.debug("interaction_id {} ya en buffer, ignorando", entry["interaction_id"])
                return
            if len(self._buffer) >= self._max_buffer:
                dropped = self._buffer.pop(0)
                logger.warning(
                    "Buffer lleno, descartando entrada vieja: "
                    "partida_estudiante_id={}",
                    dropped.get("partida_estudiante_id"),
                )
            self._buffer.append(entry)
            if len(self._buffer) >= self._batch_size:
                should_flush = True
        if should_flush:
            threading.Thread(target=self._flush, daemon=True).start()

    def flush(self) -> None:
        self._flush()

    def _flush(self) -> None:
        with self._lock:
            to_save = self._buffer
            self._buffer = []
        if not to_save:
            return
        try:
            repo = self._repo_factory()
            repo.save_batch(to_save)
            logger.info("Flushed {} retroalimentaciones a DB", len(to_save))
        except Exception as e:
            logger.error("Flush a DB falló ({} entradas): {}", len(to_save), e)
            with self._lock:
                remaining = self._max_buffer - len(self._buffer)
                if remaining > 0:
                    self._buffer = to_save[-remaining:] + self._buffer

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        logger.info(
            "Buffer iniciado: interval={}s batch={} max={}",
            self._flush_interval,
            self._batch_size,
            self._max_buffer,
        )

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        self._flush()
        logger.info("Buffer detenido")

    def _run_loop(self) -> None:
        while self._running:
            time.sleep(self._flush_interval)
            self._flush()
