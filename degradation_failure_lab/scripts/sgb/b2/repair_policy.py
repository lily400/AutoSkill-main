"""Evidence-bound repair policy for B2 qualification classes."""


def repair_policy(qualification: str) -> dict:
    """Return the minimum accepted defect count for an eligible repair class.

    A = multi-defect joint repair; B = exactly-one-defect repair.
    C/D/E/NOT_RUN are intentionally not repairable through this path.
    """
    policies = {
        "A": {"mode": "JOINT", "minimum_accepted": 2},
        "B": {"mode": "SINGLE_DEFECT", "minimum_accepted": 1},
    }
    if qualification not in policies:
        raise ValueError(f"Qualification {qualification!r} is not eligible for automatic Skill repair")
    return dict(policies[qualification])
