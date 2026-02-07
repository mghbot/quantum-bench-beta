import numpy as np
from .base import BaseProbe
from typing import Any, Dict


class FidelityProbe(BaseProbe):
    """Computes Hellinger fidelity between measured distribution and ideal."""
    name = "fidelity"

    def __init__(self):
        self._fidelity = 0.0
        self._success_prob = None

    def post_execute(self, result, descriptor):
        probs = result.probabilities
        n = result.n_qubits
        all_states = [format(i, f'0{n}b') for i in range(2**n)]

        # Measured distribution
        p = np.array([probs.get(s, 0.0) for s in all_states])

        # For Grover: success probability is the key metric
        if descriptor["type"] == "grover":
            target_bs = format(descriptor["target_state"], f'0{n}b')
            self._success_prob = probs.get(target_bs, 0.0)

        # Hellinger fidelity against uniform (baseline) — 
        # higher means more structured output
        q = np.ones(2**n) / (2**n)  # uniform
        self._fidelity = float(np.sum(np.sqrt(p * q)))**2

    def get_metrics(self) -> Dict[str, Any]:
        metrics = {
            "hellinger_vs_uniform": round(self._fidelity, 6),
        }
        if self._success_prob is not None:
            metrics["grover_success_probability"] = round(self._success_prob, 6)
        return metrics

    def reset(self):
        self._fidelity = 0.0
        self._success_prob = None
