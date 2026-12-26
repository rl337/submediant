"""Fixed-window measurements of air velocity before jet filtering."""
import numpy as np

from .component_model import require


class JetSignature:
    """Recover signed mean and RMS velocity in m/s from equal-length windows."""
    implementation_id = "submediant.jet-velocity-moments-v1"

    def features(self, moments: np.ndarray, window_frames: int) -> np.ndarray:
        """Final axes are window and (sum of velocities, sum of squared velocities)."""
        values = np.asarray(moments, dtype=float)
        require(type(window_frames) is int and window_frames > 0, "Invalid window width")
        require(values.ndim >= 2 and values.shape[-1] == 2 and values.size > 0
                and np.isfinite(values).all(), "Expected finite velocity moments")
        mean, power = np.moveaxis(values, -1, 0)/window_frames
        require((power >= 0).all(), "Negative jet power")
        rms = np.sqrt(power)
        require((abs(mean) <= rms*(1+1e-10)).all(), "Mean velocity exceeds RMS")
        return np.stack((mean, rms), axis=-1)
