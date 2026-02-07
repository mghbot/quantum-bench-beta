def qaoa_descriptor(n_qubits, edges=None, p_layers=1, params=None):
    """
    Pure descriptor for QAOA MaxCut.
    edges: list of (i, j) tuples defining the graph
    """
    if edges is None:
        # Default: ring graph
        edges = [(i, (i + 1) % n_qubits) for i in range(n_qubits)]
    if params is None:
        # gamma and beta for each layer
        params = [0.5] * p_layers + [0.5] * p_layers  # [gammas..., betas...]
    return {
        "type": "qaoa",
        "n_qubits": n_qubits,
        "edges": edges,
        "p_layers": p_layers,
        "params": params
    }
