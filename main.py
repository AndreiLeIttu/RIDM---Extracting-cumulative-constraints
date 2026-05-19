from utils import *
from infer_cumulative_constraint import *

if __name__ == "__main__":
    filename = "Bl2001.dzn" # CHANGE THIS TO TEST OTHER FILES - will also be changed in the future to get this name from an input file

    n_tasks, n_res, d, rr, rc, suc = parse_rcpsp_dzn(filename)

    # Parameters for inferred cumulative constraint - TODO change the way they are defined to be taken from an input file
    c = 3          # artificial capacity
    M = 3          # max artificial usage per task
    LAMBDA = 1
    q = 1
    S_max = 10
    num_inferred_constraints = 2


    inferred_constraints = []

    for _ in range(num_inferred_constraints):
        result = infer_cumulative_constraint(
            d=d,
            rr=rr,
            rc=rc,
            suc=suc,
            c=c,
            M=M,
            LAMBDA=LAMBDA,
            q=q,
            S_max=S_max,
            inferred_constraints=inferred_constraints,
            max_iterations=100
        )

        if result is None:
            break

        inferred_constraints = result
    
    print_inferred_constraints(inferred_constraints)
