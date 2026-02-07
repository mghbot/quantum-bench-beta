def qft_descriptor(n_qubits, initial_state=None):
    """Pure descriptor for QFT."""
    if initial_state is None:
        initial_state = 1  # |1> state for non-trivial output
    return {
        "type": "qft",
        "n_qubits": n_qubits,
        "initial_state": initial_state,
        "params": {}
    }
