from .base import BaseProbe
from typing import Any, Dict


class DepthProbe(BaseProbe):
    name = "depth"

    def __init__(self):
        self._depth = 0
        self._gate_counts = {}

    def post_compile(self, circuit, adapter, descriptor):
        self._depth = adapter.get_circuit_depth(circuit)
        self._gate_counts = adapter.get_gate_counts(circuit)

    def get_metrics(self) -> Dict[str, Any]:
        total_gates = sum(self._gate_counts.values())
        return {
            "circuit_depth": self._depth,
            "total_gates": total_gates,
            "gate_counts": self._gate_counts,
        }

    def reset(self):
        self._depth = 0
        self._gate_counts = {}
