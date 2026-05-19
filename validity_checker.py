import gurobipy as gp
from gurobipy import GRB


def check_validity(y_candidate, c, rr, rc, precedes, time_limit=None):
    """
    Checks whether candidate y is valid.

    Returns:
      valid: bool
      bad_set: list[int]

    If invalid, bad_set contains the tasks that can overlap and violate:
        sum_i y[i] <= c
    """

    n = len(y_candidate)
    n_res = len(rc)

    checker = gp.Model("validity_checker")
    checker.Params.OutputFlag = 0

    if time_limit is not None:
        checker.Params.TimeLimit = time_limit

    x = [
        checker.addVar(vtype=GRB.BINARY, name=f"x_{i}")
        for i in range(n)
    ]

    # Original resource feasibility:
    # For every original resource r:
    #     sum_i rr[r][i] x[i] <= rc[r]
    for r in range(n_res):
        checker.addConstr(
            gp.quicksum(rr[r][i] * x[i] for i in range(n)) <= rc[r],
            name=f"original_resource_{r}"
        )

    # Precedence incompatibility:
    # If i precedes j, they cannot overlap.
    for i in range(n):
        for j in range(n):
            if precedes[i][j]:
                checker.addConstr(
                    x[i] + x[j] <= 1,
                    name=f"precedence_incompat_{i}_{j}"
                )

    # Try to maximize artificial resource usage.
    checker.setObjective(
        gp.quicksum(y_candidate[i] * x[i] for i in range(n)),
        GRB.MAXIMIZE
    )

    checker.optimize()

    if checker.status != GRB.OPTIMAL:
        raise RuntimeError("Validity checker did not solve to optimality")

    max_usage = checker.ObjVal

    if max_usage <= c + 1e-6:
        return True, []

    bad_set = [
        i for i in range(n)
        if x[i].X > 0.5
    ]

    return False, bad_set