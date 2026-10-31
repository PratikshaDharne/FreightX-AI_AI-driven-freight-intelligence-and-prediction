"""Small picklable helper models used by the trained artifact."""
import numpy as np
from sklearn.isotonic import IsotonicRegression


class AvgEnsemble:
    """Weighted average of already-fitted regressors (each is a full pipeline)."""
    def __init__(self, members, weights=None):
        self.members = members
        self.weights = np.array(weights if weights is not None else [1 / len(members)] * len(members), float)
        self.weights = self.weights / self.weights.sum()

    def predict(self, X):
        return sum(w * m.predict(X) for w, m in zip(self.weights, self.members))


class CalibratedRisk:
    """Delay-probability classifier with isotonic calibration."""
    def __init__(self, clf, iso):
        self.clf, self.iso = clf, iso

    def predict_proba_pos(self, X):
        p = self.clf.predict_proba(X)[:, 1]
        return np.clip(self.iso.transform(p), 0.005, 0.995) if self.iso is not None else p
