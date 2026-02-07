import math

def grover_descriptor(n_qubits, target_state=None, iterations=None):
    """Pure descriptor - no SDK imports."""
    if target_state is None:
        target_state = 2**n_qubits - 1  # default: all 1s
    if iterations is None:
        iterations = max(1, int(math.pi / 4 * math.sqrt(2**n_qubits)))
    return {
        "type": "grover",
        "n_qubits": n_qubits,
        "target_state": target_state,
        "iterations": iterations,
        "params": {}
    }
