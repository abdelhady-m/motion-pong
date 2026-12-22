from dataclasses import dataclass
import numpy as np

@dataclass #automatically generates an initializer for the class
class TrackingFrame:
    state: str = "LOST"
    position: tuple[float, float] | None = None # | None indicates that the value can also be None, and = None sets its default value.
    velocity: tuple[float, float] | None = None
    normal: np.ndarray | None = None
    basis: tuple[np.ndarray, np.ndarray] | None = None
    depth: float | None = None
    depth_velocity: float | None = None

#Unlike the tuples we've been passing around, this object gives each piece of information a descriptive name.

