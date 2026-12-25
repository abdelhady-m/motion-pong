from dataclasses import dataclass
import numpy as np
import json

@dataclass #automatically generates an initializer for the class
class TrackingFrame:
    state: str = "LOST"
    position: tuple[float, float] | None = None # | None indicates that the value can also be None, and = None sets its default value.
    velocity: tuple[float, float] | None = None
    normal: np.ndarray | None = None
    basis: tuple[np.ndarray, np.ndarray] | None = None
    depth: float | None = None
    depth_velocity: float | None = None

#each piece of information is given a descriptive name.

    def to_dict(self):
        return {
            "state": self.state,

            "has_position": self.position is not None,
            "position": list(self.position) if self.position is not None else [],

            "has_velocity": self.velocity is not None,
            "velocity": list(self.velocity) if self.velocity is not None else [],

            "has_normal": self.normal is not None,
            "normal": self.normal.tolist() if self.normal is not None else [],

            "has_basis": self.basis is not None,
            "right": self.basis[0].tolist() if self.basis is not None else [], #.tolist() converts NumPy arrays into ordinary Python lists.
            "up": self.basis[1].tolist() if self.basis is not None else [],

            "has_depth": self.depth is not None,
            "depth": float(self.depth) if self.depth is not None else 0.0,

            "has_depth_velocity": self.depth_velocity is not None,
            "depth_velocity": float(self.depth_velocity) if self.depth_velocity is not None else 0.0
        }

    def to_json(self):
        return json.dumps(self.to_dict(), allow_nan=False)
    #json.dumps() converts a Python dictionary into a JSON string. The allow_nan=False argument prevents invalid JSON numeric values from being transmitted.