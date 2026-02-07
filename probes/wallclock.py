import time
import gc
from .base import BaseProbe
from typing import Any, Dict


class WallclockProbe(BaseProbe):
    name = "wallclock"

    def __init__(self):
        self._compile_start = 0
        self._compile_end = 0
        self._exec_start = 0
        self._exec_end = 0
        self._gc_was_enabled = False

    def pre_compile(self, descriptor: dict):
        self._gc_was_enabled = gc.isenabled()
        gc.disable()
        self._compile_start = time.perf_counter_ns()

    def post_compile(self, circuit, adapter, descriptor):
        self._compile_end = time.perf_counter_ns()
        self._exec_start = time.perf_counter_ns()

    def post_execute(self, result, descriptor):
        self._exec_end = time.perf_counter_ns()
        if self._gc_was_enabled:
            gc.enable()

    def get_metrics(self) -> Dict[str, Any]:
        compile_ms = (self._compile_end - self._compile_start) / 1e6
        exec_ms = (self._exec_end - self._exec_start) / 1e6
        return {
            "compile_time_ms": round(compile_ms, 3),
            "execute_time_ms": round(exec_ms, 3),
            "total_time_ms": round(compile_ms + exec_ms, 3),
        }

    def reset(self):
        self._compile_start = 0
        self._compile_end = 0
        self._exec_start = 0
        self._exec_end = 0
