from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import numpy as np

@dataclass
class BenchmarkResult:
    counts: Dict[str, int]
    n_qubits: int
    shots: int
    sdk: str
    algo: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def probabilities(self) -> Dict[str, float]:
        return {k: v / self.shots for k, v in self.counts.items()}

    @property 
    def success_probability(self) -> Optional[float]:
        """For Grover: probability of target state."""
        target = self.metadata.get("target_bitstring")
        if target and target in self.counts:
            return self.counts[target] / self.shots
        return None


class BaseAdapter(ABC):
    name: str = "base"

    @abstractmethod
    def compile_circuit(self, descriptor: dict) -> Any:
        """Compile descriptor to SDK-native circuit."""
        ...

    @abstractmethod
    def execute(self, circuit: Any, descriptor: dict, shots: int = 1024) -> BenchmarkResult:
        """Execute and return normalized results."""
        ...

    @abstractmethod
    def get_circuit_depth(self, circuit: Any) -> int:
        ...

    @abstractmethod
    def get_gate_counts(self, circuit: Any) -> Dict[str, int]:
        ...

    def run(self, descriptor: dict, shots: int = 1024) -> BenchmarkResult:
        """Full pipeline: compile + execute."""
        circuit = self.compile_circuit(descriptor)
        return self.execute(circuit, descriptor, shots)


def normalize_counts(counts: dict, n_qubits: int, little_endian: bool = False) -> Dict[str, int]:
    """Normalize bitstrings to big-endian, zero-padded."""
    normalized = {}
    for bitstring, count in counts.items():
        bs = str(bitstring).replace(" ", "")
        if little_endian:
            bs = bs[::-1]
        bs = bs.zfill(n_qubits)
        normalized[bs] = normalized.get(bs, 0) + count
    return normalized
