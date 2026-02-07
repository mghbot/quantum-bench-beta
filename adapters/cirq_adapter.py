from .base import BaseAdapter, BenchmarkResult, normalize_counts
from typing import Any, Dict
import numpy as np


class CirqAdapter(BaseAdapter):
    name = "cirq"

    def compile_circuit(self, descriptor: dict) -> Any:
        import cirq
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
        import cirq
        sim = cirq.Simulator()
        result = sim.run(circuit, repetitions=shots)
        n = descriptor["n_qubits"]
        qubits = sorted(circuit.all_qubits())

        # Build counts from per-qubit measurement keys
        counts = {}
        for i in range(shots):
            bits = ""
            for idx, q in enumerate(qubits):
                bits += str(result.measurements[f'q{idx}'][i, 0])
            counts[bits] = counts.get(bits, 0) + 1

        norm_counts = normalize_counts(counts, n, little_endian=False)

        meta = {}
        if descriptor["type"] == "grover":
            target = descriptor["target_state"]
            meta["target_bitstring"] = format(target, f'0{n}b')

        return BenchmarkResult(
            counts=norm_counts, n_qubits=n, shots=shots,
            sdk="cirq", algo=descriptor["type"], metadata=meta
        )

    def get_circuit_depth(self, circuit: Any) -> int:
        import cirq
        return len(cirq.Circuit(circuit.all_operations()))

    def get_gate_counts(self, circuit: Any) -> Dict[str, int]:
        counts = {}
        for op in circuit.all_operations():
            name = op.gate.__class__.__name__
            counts[name] = counts.get(name, 0) + 1
        return counts

    def _add_measurements(self, ops, qubits):
        """Add per-qubit measurements with unique keys."""
        import cirq
        for idx, q in enumerate(qubits):
            ops.append(cirq.measure(q, key=f'q{idx}'))

    # --- Circuit builders ---

    def _build_grover(self, desc):
        import cirq
        n = desc["n_qubits"]
        target = desc["target_state"]
        iters = desc["iterations"]
        qubits = cirq.LineQubit.range(n)
        ops = []

        ops.extend([cirq.H(q) for q in qubits])

        for _ in range(iters):
            target_bits = format(target, f'0{n}b')
            for i, bit in enumerate(target_bits):
                if bit == '0':
                    ops.append(cirq.X(qubits[i]))

            if n == 2:
                ops.append(cirq.CZ(qubits[0], qubits[1]))
            else:
                ops.append(cirq.H(qubits[-1]))
                ops.append(cirq.X(qubits[-1]).controlled_by(*qubits[:-1]))
                ops.append(cirq.H(qubits[-1]))

            for i, bit in enumerate(target_bits):
                if bit == '0':
                    ops.append(cirq.X(qubits[i]))

            ops.extend([cirq.H(q) for q in qubits])
            ops.extend([cirq.X(q) for q in qubits])
            ops.append(cirq.H(qubits[-1]))
            if n == 2:
                ops.append(cirq.CNOT(qubits[0], qubits[1]))
            else:
                ops.append(cirq.X(qubits[-1]).controlled_by(*qubits[:-1]))
            ops.append(cirq.H(qubits[-1]))
            ops.extend([cirq.X(q) for q in qubits])
            ops.extend([cirq.H(q) for q in qubits])

        self._add_measurements(ops, qubits)
        return cirq.Circuit(ops)

    def _build_qft(self, desc):
        import cirq
        n = desc["n_qubits"]
        initial = desc["initial_state"]
        qubits = cirq.LineQubit.range(n)
        ops = []

        for i in range(n):
            if (initial >> i) & 1:
                ops.append(cirq.X(qubits[i]))

        for i in range(n):
            ops.append(cirq.H(qubits[i]))
            for j in range(i + 1, n):
                angle = np.pi / 2**(j - i)
                ops.append(cirq.CZPowGate(exponent=angle / np.pi)(qubits[j], qubits[i]))

        for i in range(n // 2):
            ops.append(cirq.SWAP(qubits[i], qubits[n - i - 1]))

        self._add_measurements(ops, qubits)
        return cirq.Circuit(ops)

    def _build_vqe(self, desc):
        import cirq
        n = desc["n_qubits"]
        depth = desc["ansatz_depth"]
        params = desc["params"]
        qubits = cirq.LineQubit.range(n)
        ops = []
        idx = 0
        for layer in range(depth):
            for q in range(n):
                ops.append(cirq.ry(params[idx])(qubits[q]))
                idx += 1
                ops.append(cirq.rz(params[idx])(qubits[q]))
                idx += 1
            for q in range(n - 1):
                ops.append(cirq.CNOT(qubits[q], qubits[q + 1]))

        self._add_measurements(ops, qubits)
        return cirq.Circuit(ops)

    def _build_qaoa(self, desc):
        import cirq
        n = desc["n_qubits"]
        edges = desc["edges"]
        p = desc["p_layers"]
        params = desc["params"]
        gammas = params[:p]
        betas = params[p:]
        qubits = cirq.LineQubit.range(n)
        ops = []

        ops.extend([cirq.H(q) for q in qubits])
        for layer in range(p):
            for i, j in edges:
                ops.append(cirq.CNOT(qubits[i], qubits[j]))
                ops.append(cirq.rz(2 * gammas[layer])(qubits[j]))
                ops.append(cirq.CNOT(qubits[i], qubits[j]))
            for q in range(n):
                ops.append(cirq.rx(2 * betas[layer])(qubits[q]))

        self._add_measurements(ops, qubits)
        return cirq.Circuit(ops)
