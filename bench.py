#!/usr/bin/env python3
"""
Quantum Bench — Cross-SDK Quantum Algorithm Benchmarking
"""
import json
import time
import sys
import sqlite3
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional
from pathlib import Path

from lib.circuits import grover_descriptor, qft_descriptor, vqe_descriptor, qaoa_descriptor
from adapters import ADAPTERS
from probes import WallclockProbe, DepthProbe, FidelityProbe


ALGO_FACTORIES = {
    "grover": grover_descriptor,
    "qft": qft_descriptor,
    "vqe": vqe_descriptor,
    "qaoa": qaoa_descriptor,
}


@dataclass
class MetricRecord:
    algo: str
    sdk: str
    n_qubits: int
    repeat_id: int
    probe: str
    metric_name: str
    value: Any
    unit: str
    timestamp_ms: int
    seed: int


def init_db(path: str = "metrics.db") -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS metrics (
            algo TEXT, sdk TEXT, n_qubits INTEGER, repeat_id INTEGER,
            probe TEXT, metric_name TEXT, value REAL, unit TEXT,
            timestamp_ms INTEGER, seed INTEGER
        )
    """)
    conn.commit()
    return conn


def store_metrics(conn: sqlite3.Connection, records: List[MetricRecord]):
    for r in records:
        conn.execute(
            "INSERT INTO metrics VALUES (?,?,?,?,?,?,?,?,?,?)",
            (r.algo, r.sdk, r.n_qubits, r.repeat_id, r.probe,
             r.metric_name, r.value, r.unit, r.timestamp_ms, r.seed)
        )
    conn.commit()


def run_benchmark(
    algos: List[str] = None,
    sdks: List[str] = None,
    qubit_range: List[int] = None,
    shots: int = 1024,
    repeats: int = 5,
    seed: int = 42,
    db_path: str = "metrics.db"
) -> str:
    if algos is None:
        algos = ["grover", "qft", "vqe", "qaoa"]
    if sdks is None:
        sdks = ["qiskit", "braket", "cirq"]
    if qubit_range is None:
        qubit_range = [2, 3, 4]

    conn = init_db(db_path)
    probes = [WallclockProbe(), DepthProbe(), FidelityProbe()]
    total_jobs = len(algos) * len(sdks) * len(qubit_range) * repeats
    completed = 0

    print(f"\n{'='*60}")
    print(f"  QUANTUM BENCH — Cross-SDK Benchmarking")
    print(f"  Algos: {algos}")
    print(f"  SDKs: {sdks}")
    print(f"  Qubits: {qubit_range}")
    print(f"  Shots: {shots} | Repeats: {repeats}")
    print(f"  Total jobs: {total_jobs}")
    print(f"{'='*60}\n")

    for algo in algos:
        factory = ALGO_FACTORIES[algo]
        for n_qubits in qubit_range:
            descriptor = factory(n_qubits)
            for sdk_name in sdks:
                adapter_cls = ADAPTERS.get(sdk_name)
                if adapter_cls is None:
                    print(f"  [SKIP] Unknown SDK: {sdk_name}")
                    continue
                adapter = adapter_cls()

                for rep in range(repeats):
                    completed += 1
                    tag = f"[{completed}/{total_jobs}] {algo}/{sdk_name}/{n_qubits}q/rep{rep}"

                    for p in probes:
                        p.reset()

                    try:
                        # Pre-compile hooks
                        for p in probes:
                            p.pre_compile(descriptor)

                        # Compile
                        circuit = adapter.compile_circuit(descriptor)

                        # Post-compile hooks
                        for p in probes:
                            p.post_compile(circuit, adapter, descriptor)

                        # Execute
                        result = adapter.execute(circuit, descriptor, shots=shots)

                        # Post-execute hooks
                        for p in probes:
                            p.post_execute(result, descriptor)

                        # Collect metrics
                        ts = int(time.time() * 1000)
                        records = []
                        for p in probes:
                            metrics = p.get_metrics()
                            for metric_name, value in metrics.items():
                                if isinstance(value, dict):
                                    # Flatten gate counts etc
                                    value = json.dumps(value)
                                    unit = "json"
                                elif "time" in metric_name or "ms" in metric_name:
                                    unit = "ms"
                                elif "fidelity" in metric_name or "probability" in metric_name:
                                    unit = "ratio"
                                elif "depth" in metric_name or "gates" in metric_name:
                                    unit = "count"
                                else:
                                    unit = "unknown"

                                records.append(MetricRecord(
                                    algo=algo, sdk=sdk_name, n_qubits=n_qubits,
                                    repeat_id=rep, probe=p.name, metric_name=metric_name,
                                    value=value if not isinstance(value, str) else 0,
                                    unit=unit, timestamp_ms=ts, seed=seed
                                ))

                        store_metrics(conn, records)
                        print(f"  ✓ {tag}")

                    except Exception as e:
                        print(f"  ✗ {tag} — {type(e).__name__}: {e}")

    conn.close()
    print(f"\n{'='*60}")
    print(f"  Done. Metrics saved to {db_path}")
    print(f"{'='*60}\n")
    return db_path
