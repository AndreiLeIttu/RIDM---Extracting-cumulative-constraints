import gurobipy as gp
from gurobipy import GRB

from utils import compute_precedence_closure
from validity_checker import check_validity

def infer_cumulative_constraint(
    d,
    rr,
    suc,
    rc,
    c,
    M,
    LAMBDA,
    q, 
    S_max,
    inferred_constraints = None,
    max_iterations = 100
):
    n = len(d)
    if inferred_constraints is None: 
        inferred_constraints = []
    K = len(inferred_constraints)

    ro = [0.0 for _ in range(n)]
    u = [0 for _ in range(n)]

    for constraint in inferred_constraints:
        for i in range(n):
            ro[i]+=constraint["z"][i]

    for i in range(n):
        ro[i]/=max(1, K)
        if ro[i] > 0:
            u[i] = 1
        
    precedes = compute_precedence_closure(suc)

    # Create model
    model = gp.Model("cumulative_constraint_inference")
    model.Params.OutputFlag = 0

    y = [0 for _ in range(n)] # Artificial resource usage
    z = [0 for _ in range(n)] # Support indicators

    for i in range(n):
        z[i] = model.addVar(vtype=GRB.BINARY, name=f"z_{i}")
        y[i] = model.addVar(lb=0, ub=M, vtype=GRB.INTEGER, name=f"y_{i}")

    # Objective
    model.setObjective(
        gp.quicksum(d[i]*y[i] for i in range(n)) - LAMBDA * gp.quicksum(ro[i]*z[i] for i in range(n)),
        GRB.MAXIMIZE
    )

    # Constraints
    for i in range(n):
        model.addConstr(y[i] <= M*z[i], name=f"artificial_resource_upper_{i}")
        model.addConstr(z[i] <= y[i], name=f"artificial_resource_lower_{i}")

    model.addConstr(gp.quicksum(z[i] for i in range(n)) <= S_max, name="limit_selected_tasks")

    model.addConstr(gp.quicksum((1-u[i])*z[i] for i in range(n)) >= q, name="hard_diversity")

    # Solve
    for iteration in range(max_iterations):
        model.optimize()

        if model.status != GRB.OPTIMAL:
            return None

        y_candidate = [int(round(y[i].X)) for i in range(n)]
        z_candidate = [1 if y_candidate[i] > 0 else 0 for i in range(n)]

        valid, bad_set = check_validity(
            y_candidate=y_candidate,
            c=c,
            rr=rr,
            rc=rc,
            precedes=precedes
        )

        if valid:
            # print("Valid inferred cumulative constraint found.")
            # print("y =", y_candidate)
            # print("objective =", model.ObjVal)
            inferred_constraints.append({
                "y": y_candidate,
                "z": z_candidate,
                "c": c
            })
            return inferred_constraints

        # Add validity cut:
        # For this overlapping set, artificial usage must not exceed c.
        model.addConstr(
            gp.quicksum(y[i] for i in bad_set) <= c,
            name=f"validity_cut_{iteration}"
        )

    print("Reached maximum number of iterations without finding a valid constraint.")
    return None