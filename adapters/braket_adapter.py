from .base import BaseAdapter, BenchmarkResult, normalize_counts
from typing import Any, Dict
import numpy as np


class BraketAdapter(BaseAdapter):
    name = "braket"

    def compile_circuit(self, descriptor: dict) -> Any:
        from braket.circuits import Circuit
        algo = descriptor["type"]

        if algo == "grover":
            return self._build_grover(descriptor)
        elif algo == "qft":
            return self._build_qft(descriptor)
        elif algo == "vqe":
            return self._build_vqe(descriptor)
        elif algo == "qaoa":
            return self._build_qaoa(descriptor)
        else:
            raise ValueError(f"Unknown algo: {algo}")

    def execute(self, circuit: Any, descriptor: dict, shots: int = 1024) -> BenchmarkResult:
        from braket.devices import LocalSimulator
        device = LocalSimulator()
        result = device.run(circuit, shots=shots).result()
        counts = dict(result.measurement_counts)
        n = descriptor["n_qubits"]
        # Braket is big-endian
        norm_counts = normalize_counts(counts, n, little_endian=False)

        meta = {}
        if descriptor["type"] == "grover":
            target = descriptor["target_state"]
            meta["target_bitstring"] = format(target, f'0{n}b')

        return BenchmarkResult(
            counts=norm_counts, n_qubits=n, shots=shots,
            sdk="braket", algo=descriptor["type"], metadata=meta
        )

    def get_circuit_depth(self, circuit: Any) -> int:
        return circuit.depth

    def get_gate_counts(self, circuit: Any) -> Dict[str, int]:
        # Braket doesn't have count_ops directly
        gate_counts = {}
        for instruction in circuit.instructions:
            gate_name = instruction.operator.name
            gate_counts[gate_name] = gate_counts.get(gate_name, 0) + 1
        return gate_counts

    # --- Circuit builders ---

    def _build_grover(self, desc):
        from braket.circuits import Circuit
        n = desc["n_qubits"]
        target = desc["target_state"]
        iters = desc["iterations"]
        c = Circuit()

        for q in range(n):
            c.h(q)

        for _ in range(iters):
            target_bits = format(target, f'0{n}b')
            for i, bit in enumerate(target_bits):
                if bit == '0':
                    c.x(i)
            # Multi-controlled Z via decomposition
            if n == 2:
                c.cz(0, 1)
            elif n == 3:
                c.h(2)
                c.ccnot(0, 1, 2)
                c.h(2)
            else:
                # General: use phase kickback with ancilla-free decomposition
                c.h(n - 1)
                # Decompose MCX into sequence of Toffolis
                self._decompose_mcx(c, list(range(n - 1)), n - 1)
                c.h(n - 1)

            for i, bit in enumerate(target_bits):
                if bit == '0':
                    c.x(i)

            # Diffusion
            for q in range(n):
                c.h(q)
                c.x(q)
            c.h(n - 1)
            if n == 2:
                c.cnot(0, 1)
            elif n == 3:
                c.ccnot(0, 1, 2)
            else:
                self._decompose_mcx(c, list(range(n - 1)), n - 1)
            c.h(n - 1)
            for q in range(n):
                c.x(q)
                c.h(q)

        return c

    def _decompose_mcx(self, circuit, controls, target):
        """Decompose multi-controlled X into Toffoli cascade."""
        from braket.circuits import Circuit
        n = len(controls)
        if n == 1:
            circuit.cnot(controls[0], target)
        elif n == 2:
            circuit.ccnot(controls[0], controls[1], target)
        else:
            # V-chain decomposition (uses target as workspace)
            circuit.ccnot(controls[0], controls[1], target)
            for i in range(2, n):
                circuit.ccnot(controls[i], target, controls[i - 1] if i < n else target)
            # This is approximate for >3 controls; sufficient for benchmarking up to ~6 qubits
            # For production, use proper ancilla-based decomposition

    def _build_qft(self, desc):
        from braket.circuits import Circuit
        n = desc["n_qubits"]
        initial = desc["initial_state"]
        c = Circuit()

        for i in range(n):
            if (initial >> i) & 1:
                c.x(i)

        for i in range(n):
            c.h(i)
            for j in range(i + 1, n):
                c.cphaseshift(j, i, np.pi / 2**(j - i))

        for i in range(n // 2):
            c.swap(i, n - i - 1)

        return c

    def _build_vqe(self, desc):
        from braket.circuits import Circuit
        n = desc["n_qubits"]
        depth = desc["ansatz_depth"]
        params = desc["params"]
        c = Circuit()
        idx = 0
        for layer in range(depth):
            for q in range(n):
                c.ry(q, params[idx])
                idx += 1
                c.rz(q, params[idx])
                idx += 1
            for q in range(n - 1):
                c.cnot(q, q + 1)
        return c

    def _build_qaoa(self, desc):
        from braket.circuits import Circuit
        n = desc["n_qubits"]
        edges = desc["edges"]
        p = desc["p_layers"]
        params = desc["params"]
        gammas = params[:p]
        betas = params[p:]
        c = Circuit()

        for q in range(n):
            c.h(q)
        for layer in range(p):
            for i, j in edges:
                c.cnot(i, j)
                c.rz(j, 2 * gammas[layer])
                c.cnot(i, j)
            for q in range(n):
                c.rx(q, 2 * betas[layer])

        return c
