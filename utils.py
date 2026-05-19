import re

def read_int(name, text):
    m = re.search(rf"{name}\s*=\s*(\d+)\s*;", text)
    if not m:
        raise ValueError(f"Could not find integer field {name}")
    return int(m.group(1))

def read_int_array(name, text):
    m = re.search(rf"{name}\s*=\s*\[(.*?)\]\s*;", text, re.S)
    if not m:
        raise ValueError(f"Could not find array field {name}")
    content = m.group(1)
    return [int(x) for x in re.findall(r"-?\d+", content)]

def read_matrix(name, text):
    m = re.search(rf"{name}\s*=\s*\[\|(.*?)\|\]\s*;", text, re.S)
    if not m:
        raise ValueError(f"Could not find matrix field {name}")

    content = m.group(1)

    rows = content.split("|")
    matrix = []
    for row in rows:
        nums = [int(x) for x in re.findall(r"-?\d+", row)]
        if nums:
            matrix.append(nums)

    return matrix

def read_suc(name, n_tasks, text):
    m = re.search(rf"{name}\s*=\s*\[(.*?)\]\s*;", text, re.S)
    if not m:
        raise ValueError(f"Could not find successor field {name}")

    content = m.group(1)

    sets = re.findall(r"\{(.*?)\}", content, re.S)
    if len(sets) != n_tasks:
        raise ValueError(
            f"Expected {n_tasks} successor sets, found {len(sets)}"
        )

    successors = []
    for s in sets:
        nums = [int(x) for x in re.findall(r"\d+", s)]
        # Convert MiniZinc 1-based indexing to Python 0-based indexing
        successors.append([j - 1 for j in nums])

    return successors

def parse_rcpsp_dzn(filename):
    """
    Expected fields: n_res, rc, n_tasks, d, rr, suc
    """

    with open(filename, "r") as f:
        text = f.read()

    n_res = read_int("n_res", text)
    rc = read_int_array("rc", text)
    n_tasks = read_int("n_tasks", text)
    d = read_int_array("d", text)
    rr = read_matrix("rr", text)
    suc = read_suc("suc", n_tasks, text)

    if len(rc) != n_res:
        raise ValueError("len(rc) does not match n_res")

    if len(d) != n_tasks:
        raise ValueError("len(d) does not match n_tasks")

    if len(rr) != n_res:
        raise ValueError("rr does not have n_res rows")

    for row in rr:
        if len(row) != n_tasks:
            raise ValueError("Each row of rr must have n_tasks entries")

    return n_tasks, n_res, d, rr, rc, suc

def compute_precedence_closure(suc):
    """
    Returns a matrix precedes[i][j] = True if i is an ancestor/predecessor of j.
    """
    n = len(suc)
    precedes = [[False for _ in range(n)] for _ in range(n)]

    for i in range(n):
        stack = list(suc[i])
        while stack:
            j = stack.pop()
            if not precedes[i][j]:
                precedes[i][j] = True
                stack.extend(suc[j])

    return precedes

def print_inferred_constraints(inferred_constraints, one_based=True):

    if not inferred_constraints:
        print("No inferred constraints found.")
        return

    for k, constraint in enumerate(inferred_constraints, start=1):
        y = constraint["y"]
        z = constraint["z"]
        c = constraint["c"]

        support = [
            i + 1 if one_based else i
            for i, zi in enumerate(z)
            if zi == 1
        ]

        terms = []
        for i, yi in enumerate(y):
            if yi > 0:
                task_id = i + 1 if one_based else i
                terms.append(f"{yi}*x_{task_id}")

        lhs = " + ".join(terms) if terms else "0"

        print(f"\nInferred constraint {k}:")
        print(f"  {lhs} <= {c}")
        print(f"  y = {y}")
        # print(f"  support = {support}")