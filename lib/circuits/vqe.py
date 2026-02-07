def vqe_descriptor(n_qubits, hamiltonian=None, ansatz_depth=1, params=None):
    """
    Pure descriptor for VQE.
    hamiltonian: list of (coeff, pauli_string) e.g. [(0.5, "ZZ"), (-1.0, "X_"), (0.3, "_X")]
    underscore = identity on that qubit
    """
    if hamiltonian is None:
        # Default: simple H2-like hamiltonian for 2 qubits
        hamiltonian = [
            (-1.0526, "__"),
            (0.3979, "ZZ"),
            (-0.3979, "Z_"),
            (-0.0113, "_Z"),
            (0.1809, "XX")
        ]
        if n_qubits > 2:
            # Extend with ZZ chain for larger systems
            hamiltonian = [(-1.0, "__"*( n_qubits//2))]
            for i in range(n_qubits - 1):
                term = "_" * i + "ZZ" + "_" * (n_qubits - i - 2)
                hamiltonian.append((0.5, term))
            for i in range(n_qubits):
                term = "_" * i + "X" + "_" * (n_qubits - i - 1)
                hamiltonian.append((-0.25, term))
    if params is None:
        params = [0.1] * (n_qubits * ansatz_depth * 2)  # ry + rz per qubit per layer
    return {
        "type": "vqe",
        "n_qubits": n_qubits,
        "hamiltonian": hamiltonian,
        "ansatz_depth": ansatz_depth,
        "params": params
    }
