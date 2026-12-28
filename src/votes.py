"""Use the same complete contests in both vote summaries."""

import numpy as np


def vote_totals(cand):
    v = cand.votes.where(np.isfinite(cand.votes) & (cand.votes >= 0))
    g = v.groupby(cand.seat_id)
    t = g.agg(["size", "count", "sum", "max"])
    t["squares"] = v.pow(2).groupby(cand.seat_id).sum()
    return t[(t["count"] == t["size"]) & (t["sum"] > 0)]
