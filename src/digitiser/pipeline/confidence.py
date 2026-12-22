"""Review flags are heuristics, not probabilities of correctness."""

THRESHOLD = 0.93


def score(confidence, swapped, problems):
    if problems:
        return 0.0
    if swapped:
        confidence *= 0.75
    return round(max(0.0, min(confidence, 1.0)), 3)
