from .base import BaseAdapter, BenchmarkResult, normalize_counts
from typing import Any, Dict
import numpy as np


class QiskitAdapter(BaseAdapter):
    name = "qiskit"

    def compile_circuit(self, descriptor: dict) -> Any:
        from qiskit import QuantumCircuit, transpile
        algo = descriptor["type"]
        n = descriptor["n_qubits"]

        if algo == "grover":
            qc = self._build_grover(descriptor)
        elif algo == "qft":
            qc = self._build_qft(descriptor)
        elif algo == "vqe":
            qc = self._build_vqe(descriptor)
        elif algo == "qaoa":
            qc = self._build_qaoa(descriptor)
        else:
            raise ValueError(f"Unknown algo: {algo}")

        compiled = transpile(qc, optimization_level=3)
        return compiled

    def execute(self, circuit: Any, descriptor: dict, shots: int = 1024) -> BenchmarkResult:
        from qiskit_aer import AerSimulator
        sim = AerSimulator()
        circuit.save_statevector()
        from qiskit import transpile
        t_circ = transpile(circuit, sim)
        result = sim.run(t_circ, shots=shots).result()
        counts = result.get_counts()
        n = descriptor["n_qubits"]
        # Qiskit is little-endian
        norm_counts = normalize_counts(counts, n, little_endian=True)

        meta = {}
        if descriptor["type"] == "grover":
            target = descriptor["target_state"]
            meta["target_bitstring"] = format(target, f'0{n}b')

        return BenchmarkResult(
            counts=norm_counts, n_qubits=n, shots=shots,
            sdk="qiskit", algo=descriptor["type"], metadata=meta
        )

    def get_circuit_depth(self, circuit: Any) -> int:
        return circuit.depth()

    def get_gate_counts(self, circuit: Any) -> Dict[str, int]:
        return dict(circuit.count_ops())

    # --- Circuit builders ---

    def _build_grover(self, desc):
        from qiskit import QuantumCircuit
        n = desc["n_qubits"]
        target = desc["target_state"]
        iters = desc["iterations"]
        qc = QuantumCircuit(n, n)

        # Initial superposition
        qc.h(range(n))

        for _ in range(iters):
            # Oracle: flip target state
            target_bits = format(target, f'0{n}b')
            for i, bit in enumerate(target_bits):
                if bit == '0':
                    qc.x(i)
            qc.h(n - 1)
            qc.mcx(list(range(n - 1)), n - 1)
            qc.h(n - 1)
            for i, bit in enumerate(target_bits):
                if bit == '0':
                    qc.x(i)

            # Diffusion
            qc.h(range(n))
            qc.x(range(n))
            qc.h(n - 1)
            qc.mcx(list(range(n - 1)), n - 1)
            qc.h(n - 1)
            qc.x(range(n))
            qc.h(range(n))

        qc.measure(range(n), range(n))
        return qc

    def _build_qft(self, desc):
        from qiskit import QuantumCircuit
        n = desc["n_qubits"]
        initial = desc["initial_state"]
        qc = QuantumCircuit(n, n)

        # Encode initial state
        for i in range(n):
            if (initial >> i) & 1:
                qc.x(i)

        # QFT
        for i in range(n):
            qc.h(i)
            for j in range(i + 1, n):
                qc.cp(np.pi / 2**(j - i), j, i)

        # Swap
        for i in range(n // 2):
            qc.swap(i, n - i - 1)

        qc.measure(range(n), range(n))
        return qc

    def _build_vqe(self, desc):
        from qiskit import QuantumCircuit
        n = desc["n_qubits"]
        depth = desc["ansatz_depth"]
        params = desc["params"]
        qc = QuantumCircuit(n, n)
        idx = 0
        for layer in range(depth):
            for q in range(n):
                qc.ry(params[idx], q)
                idx += 1
                qc.rz(params[idx], q)
                idx += 1
            for q in range(n - 1):
                qc.cx(q, q + 1)
        qc.measure(range(n), range(n))
        return qc

    def _build_qaoa(self, desc):
        from qiskit import QuantumCircuit
        n = desc["n_qubits"]
        edges = desc["edges"]
        p = desc["p_layers"]
        params = desc["params"]
        gammas = params[:p]
        betas = params[p:]
        qc = QuantumCircuit(n, n)

        qc.h(range(n))
        for layer in range(p):
            # Cost unitary
            for i, j in edges:
                qc.cx(i, j)
                qc.rz(2 * gammas[layer], j)
                qc.cx(i, j)
            # Mixer unitary
            for q in range(n):
                qc.rx(2 * betas[layer], q)

        qc.measure(range(n), range(n))
        return qc
