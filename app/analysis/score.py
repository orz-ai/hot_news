"""Convert numeric scores for analysis without changing API source values."""
import math
from typing import Optional


def numeric_score(value) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        score = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return score if math.isfinite(score) else None
