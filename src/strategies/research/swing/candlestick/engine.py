"""Trade a signal at the next open with a time exit, or a stop under the pattern."""

import numpy as np

EXITS = {
    "hold 5": {"hold": 5},
    "hold 10": {"hold": 10},
    "stop and 2R target": {"hold": 20, "reward": 2.0},
}


def trades(day, open_, high, low, close, signal, floor, *, hold, reward=None):
    """One position per stock. `floor` is the pattern low, used as the stop when `reward` is set."""
    out, free = [], 0
    n = len(day)
    for i in np.flatnonzero(signal):
        start = i + 1
        if i < free or start >= n or day[start] != day[i] + 1:
            continue
        price = open_[start]
        stop = floor[i] if reward else None
        if reward and not price > stop:
            continue
        for k in range(start, n):
            if reward:
                # If both could fill in one bar, assume the stop did.
                if low[k] <= stop:
                    exit_ = (k, min(open_[k], stop), "stop")
                    break
                target = price + reward * (price - stop)
                if high[k] >= target:
                    exit_ = (k, max(open_[k], target), "target")
                    break
            # Held for `hold` sessions, then sold at the following open.
            if k - start + 1 >= hold and k + 1 < n:
                exit_ = (k + 1, open_[k + 1], "time")
                break
        else:
            out.append((day[start], -1, price, np.nan, "open"))
            break
        k, fill, reason = exit_
        out.append((day[start], day[k], price, fill, reason))
        free = k
    return out
