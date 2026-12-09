"""Toy modal kinds on a small mode lattice (a toy illustration on synthetic data).

Inspired by Peters et al., Mode Crossing (no arXiv id, doi 10.1145/3828681).
The paper interprets modal kinds as monotone functions on a lattice of modes
and extends this to abstract types. This module is the toy's own miniature:
two axes, a tiny type grammar and hand-picked crossing rules. It does not
model the real OxCaml rules.

A kind is a pair (p, c) that bounds how far a value of the type may cross.
  p, portability axis: 0 = may cross to portable, 1 = may not.
  c, contention axis: 0 = may cross to uncontended, 1 = to shared only,
     2 = may not cross.
Smaller is better. Kinds form a product of two chains, which is a
distributive lattice.

Randomness comes from a standard-library random.Random instance passed in
by the caller, so results are fixed by the seed.
"""

P_TOP, C_TOP = 1, 2
BOT = (0, 0)
TOP = (P_TOP, C_TOP)
ALL_KINDS = [(p, c) for p in range(P_TOP + 1) for c in range(C_TOP + 1)]


def join(a, b):
    """Least upper bound (componentwise max)."""
    return (max(a[0], b[0]), max(a[1], b[1]))


def meet(a, b):
    """Greatest lower bound (componentwise min)."""
    return (min(a[0], b[0]), min(a[1], b[1]))


def leq(a, b):
    """Lattice order."""
    return a[0] <= b[0] and a[1] <= b[1]


# Toy leaf kinds (toy choices). int and string are immutable plain data.
# bytes is mutable plain data. fn is a closure that may capture anything.
LEAF_KIND = {"int": (0, 0), "string": (0, 0), "bytes": (0, C_TOP), "fn": (P_TOP, 0)}
LEAVES = list(LEAF_KIND)
UNARY = ["iarray", "ref", "guarded"]

# A use site asks for a crossing. It is accepted when kind <= bound.
REQUIREMENTS = {
    "portable": (0, C_TOP),
    "shared": (P_TOP, 1),
    "uncontended": (P_TOP, 0),
    "portable_uncontended": (0, 0),
}

VIEWS = ["expanded", "argument", "constant", "opaque"]


def kind(ty, view, lib, x=TOP):
    """Kind of the toy type `ty`.

    `x` is the kind bound to the type parameter (used inside hidden bodies).
    `view` is what the checker knows about an abstract constructor app.
      expanded : looks through to the hidden definition (toy reference)
      argument : signature kind b join (m meet kind(arg))
      constant : one constant bound per constructor, f(TOP)
      opaque   : knows nothing, so the kind is TOP
    """
    tag = ty[0]
    if tag in LEAF_KIND:
        return LEAF_KIND[tag]
    if tag == "param":
        return x
    if tag == "iarray":  # immutable container, same kind as its element
        return kind(ty[1], view, lib, x)
    if tag == "ref":  # mutable cell, never crosses contention
        k = kind(ty[1], view, lib, x)
        return (k[0], C_TOP)
    if tag == "guarded":  # toy synchronized cell, at best crosses to shared
        return join(kind(ty[1], view, lib, x), (0, 1))
    if tag == "tuple":
        return join(kind(ty[1], view, lib, x), kind(ty[2], view, lib, x))
    if tag == "app":
        j = ty[1]
        if view == "opaque":
            return TOP
        if view == "constant":
            return lib["tables"][j][TOP]
        arg = kind(ty[2], view, lib, x)
        if view == "expanded":
            return lib["tables"][j][arg]
        b, m = lib["sigs"][j]
        return join(b, meet(m, arg))
    raise ValueError("unknown type tag: " + str(tag))


def gen_body(rng, depth, j):
    """Random hidden definition for abstract constructor j (may use param)."""
    if depth == 0 or rng.random() < 0.3:
        choices = LEAVES + ["param", "param"]
        return (choices[rng.randrange(len(choices))],)
    ops = UNARY + ["tuple"] + (["app"] if j > 0 else [])
    op = ops[rng.randrange(len(ops))]
    if op == "tuple":
        return ("tuple", gen_body(rng, depth - 1, j), gen_body(rng, depth - 1, j))
    if op == "app":  # only earlier constructors, so the library is acyclic
        return ("app", rng.randrange(j), gen_body(rng, depth - 1, j))
    return (op, gen_body(rng, depth - 1, j))


def build_library(rng, n_abs, depth=3):
    """Make n_abs abstract constructors with hidden bodies and kind tables.

    tables[j][x] is the exact kind of the body when the parameter has kind x.
    sigs[j] = (f(BOT), f(TOP)) is the two-number signature used by the
    argument view. Since b join ((b join m) meet x) = b join (m meet x) in a
    distributive lattice, f(TOP) is a valid choice for m.
    """
    lib = {"bodies": [], "tables": [], "sigs": []}
    for j in range(n_abs):
        body = gen_body(rng, depth, j)
        lib["bodies"].append(body)
        table = {x: kind(body, "expanded", lib, x) for x in ALL_KINDS}
        lib["tables"].append(table)
        lib["sigs"].append((table[BOT], table[TOP]))
    return lib


def check_library(lib):
    """Count constructors whose kind table is monotone and of the form
    b join (m meet x) at every lattice point. Also count how many depend on
    their argument at all (f(BOT) differs from f(TOP))."""
    passed, dependent = 0, 0
    for table, (b, m) in zip(lib["tables"], lib["sigs"]):
        mono = all(leq(table[x], table[y])
                   for x in ALL_KINDS for y in ALL_KINDS if leq(x, y))
        form = all(table[x] == join(b, meet(m, x)) for x in ALL_KINDS)
        passed += int(mono and form)
        dependent += int(b != m)
    return passed, len(lib["tables"]), dependent


def gen_type(rng, depth, p_abs, n_abs):
    """Random use-site type. Each inner node is an abstract app w.p. p_abs."""
    if depth == 0 or rng.random() < 0.25:
        return (LEAVES[rng.randrange(len(LEAVES))],)
    if rng.random() < p_abs:
        return ("app", rng.randrange(n_abs), gen_type(rng, depth - 1, p_abs, n_abs))
    ops = UNARY + ["tuple"]
    op = ops[rng.randrange(len(ops))]
    if op == "tuple":
        return ("tuple", gen_type(rng, depth - 1, p_abs, n_abs),
                gen_type(rng, depth - 1, p_abs, n_abs))
    return (op, gen_type(rng, depth - 1, p_abs, n_abs))
