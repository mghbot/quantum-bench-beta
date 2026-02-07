from .qiskit_adapter import QiskitAdapter
from .braket_adapter import BraketAdapter
from .cirq_adapter import CirqAdapter

ADAPTERS = {
    "qiskit": QiskitAdapter,
    "braket": BraketAdapter,
    "cirq": CirqAdapter,
}
