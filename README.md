# ⚛️ Quantum Bench

**Cross-SDK Quantum Algorithm Benchmarking Framework**

Vendor-neutral benchmarking tool for comparing quantum algorithm performance across Qiskit, Amazon Braket, and Cirq.

## Quick Start
```bash
# Setup
python3 -m venv .venv && source .venv/bin/activate
pip install numpy==1.24.4 && pip install -r requirements.txt

# Run full benchmark + report
python cli.py full

# Or step by step
python cli.py run --algos grover,qft --sdks qiskit,braket --qubits 2,3,4
python cli.py report
```

## Architecture

**Descriptor-First Design** — Algorithms defined as pure Python dicts, zero SDK coupling.

**Probe Injection** — Metrics captured via aspect-oriented hooks. Add a new metric = add a probe, zero changes to circuits or adapters.

**Anti-Pattern Avoided** — No circuit translation between SDKs. Always recompile from descriptor.

## Algorithms
- **Grover Search** — Optimal iterations, configurable oracle
- **QFT** — Quantum Fourier Transform with configurable initial state
- **VQE** — Variational Quantum Eigensolver with hardware-efficient ansatz
- **QAOA** — Quantum Approximate Optimization for MaxCut

## Metrics
- Wall-clock (compile + execute, GC-disabled timing)
- Circuit depth & gate counts (post-transpilation)
- Hellinger fidelity vs uniform baseline
- Grover success probability
- Statistical rigor: 5 repeats, mean ± std, σ < 2% badges

## Output
Interactive HTML report with Plotly charts: bar charts, line plots, heatmaps, and a full summary table with statistical significance indicators.

## License
Apache 2.0
