#!/usr/bin/env python3
"""CLI for Quantum Bench."""
import typer
from typing import Optional, List
from bench import run_benchmark
from report import generate_report

app = typer.Typer(name="quantum-bench", help="Cross-SDK Quantum Algorithm Benchmarking")


@app.command()
def run(
    algos: str = typer.Option("grover,qft,vqe,qaoa", help="Comma-separated algorithms"),
    sdks: str = typer.Option("qiskit,braket,cirq", help="Comma-separated SDKs"),
    qubits: str = typer.Option("2,3,4", help="Comma-separated qubit counts"),
    shots: int = typer.Option(1024, help="Shots per circuit execution"),
    repeats: int = typer.Option(5, help="Repeats per configuration"),
    seed: int = typer.Option(42, help="Random seed"),
    db: str = typer.Option("metrics.db", help="SQLite database path"),
):
    """Run benchmarks across SDKs and algorithms."""
    algo_list = [a.strip() for a in algos.split(",")]
    sdk_list = [s.strip() for s in sdks.split(",")]
    qubit_list = [int(q.strip()) for q in qubits.split(",")]

    run_benchmark(
        algos=algo_list, sdks=sdk_list, qubit_range=qubit_list,
        shots=shots, repeats=repeats, seed=seed, db_path=db
    )


@app.command()
def report(
    db: str = typer.Option("metrics.db", help="SQLite database path"),
    output: str = typer.Option("report.html", help="Output HTML file"),
):
    """Generate interactive HTML report from benchmark data."""
    generate_report(db, output)


@app.command()
def full(
    algos: str = typer.Option("grover,qft,vqe,qaoa", help="Comma-separated algorithms"),
    sdks: str = typer.Option("qiskit,braket,cirq", help="Comma-separated SDKs"),
    qubits: str = typer.Option("2,3,4", help="Comma-separated qubit counts"),
    shots: int = typer.Option(1024, help="Shots per circuit"),
    repeats: int = typer.Option(5, help="Repeats per config"),
    seed: int = typer.Option(42, help="Random seed"),
    db: str = typer.Option("metrics.db", help="Database path"),
    output: str = typer.Option("report.html", help="Report output"),
):
    """Run benchmarks and generate report in one step."""
    algo_list = [a.strip() for a in algos.split(",")]
    sdk_list = [s.strip() for s in sdks.split(",")]
    qubit_list = [int(q.strip()) for q in qubits.split(",")]

    run_benchmark(
        algos=algo_list, sdks=sdk_list, qubit_range=qubit_list,
        shots=shots, repeats=repeats, seed=seed, db_path=db
    )
    generate_report(db, output)


if __name__ == "__main__":
    app()
