"""Minimum spanning tree weight, fastest-solver entry.

Reads the single graph in /input/<id>.in and writes the MST total weight
(or -1 when disconnected) to /output/<id>.out.

Method: Kruskal.  The input format is fixed (plain decimal integers
separated by one space, LF line endings), so for large inputs the numbers
are parsed with the C scanner behind the stdlib json module, reached
directly through _json to avoid importing the whole json package (which
pulls in re and friends).  Separators become commas and the text becomes
one JSON array of integers; a dummy 0 after the final separator closes
the array and lands past the last edge triple, where the slicing below
never reaches it.  Small inputs, and any failure of that fast path, fall
back to map(int, data.split()).

Edges are kept as three parallel lists (u, v, w) sliced out of the flat
number list, and only an index list is sorted, keyed by weight, so no
per-edge tuples are built.  Union-find uses union by size with a fast
path for roots and their children (the common cases) and path halving
for deeper nodes, so a long chain cannot blow up the find cost.
Weights and the total are exact Python integers, so answers past 2**63
are written in full.
"""

import os

# Maps the two separator bytes (space, LF) to commas.
_SEPARATORS = bytes.maketrans(b" \n", b",,")


def _parse(data):
    """Return the flat list [n, m, u0, v0, w0, u1, v1, w1, ...]."""
    if len(data) > 32768:
        try:
            from _json import make_scanner

            class _Context:
                # The attribute set json.decoder.JSONDecoder hands to
                # the C scanner; only parse_int is ever exercised here,
                # since the input holds nothing but integers.
                object_hook = None
                object_pairs_hook = None
                parse_int = int
                parse_float = float
                parse_constant = staticmethod(lambda _s: 0)
                strict = True
                memo = {}

            scan = make_scanner(_Context())
            return scan("[" + data.translate(_SEPARATORS).decode() + "0]", 0)[0]
        except Exception:
            pass
    return list(map(int, data.split()))


def main():
    name = os.listdir("/input")[0]
    fd = os.open("/input/" + name, os.O_RDONLY)
    size = os.fstat(fd).st_size
    data = os.read(fd, size)
    while len(data) < size:
        chunk = os.read(fd, size - len(data))
        if not chunk:
            break
        data += chunk
    os.close(fd)

    # Header first: a lone vertex is connected with weight 0, and fewer
    # than n-1 edges can never connect n vertices.  Both answers skip
    # parsing the edge list entirely.
    space = data.find(b" ")
    newline = data.find(b"\n")
    n = int(data[:space])
    m = int(data[space + 1:newline])
    if n == 1:
        answer = 0
    elif m < n - 1:
        answer = -1
    else:
        nums = _parse(data)
        us = nums[2::3]
        vs = nums[3::3]
        ws = nums[4::3]
        # Sort edge indices by weight; ws.__getitem__ is the key, so the
        # sort compares exact integer weights without building tuples.
        # ws holds exactly the m edge weights (the dummy trailing 0 of
        # the fast parse lands in us, past the last edge, never read).
        order = sorted(range(m), key=ws.__getitem__)

        parent = list(range(n))
        comp_size = [1] * n
        total = 0
        taken = 0
        need = n - 1
        for i in order:
            a = us[i]
            b = vs[i]
            # Find a's root: parent[a] is already the root unless a sits
            # deeper than one level, which union by size makes rare.
            root_a = parent[a]
            if parent[root_a] != root_a:
                x = a
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                root_a = x
            root_b = parent[b]
            if parent[root_b] != root_b:
                x = b
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                root_b = x
            if root_a != root_b:
                if comp_size[root_a] < comp_size[root_b]:
                    root_a, root_b = root_b, root_a
                parent[root_b] = root_a
                comp_size[root_a] += comp_size[root_b]
                total += ws[i]
                taken += 1
                if taken == need:
                    break
        answer = total if taken == need else -1

    fd = os.open("/output/" + name[:-2] + "out",
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.write(fd, str(answer).encode() + b"\n")
    os.close(fd)


main()
