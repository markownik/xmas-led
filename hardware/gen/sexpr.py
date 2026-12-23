"""Minimal reader for KiCad's s-expression files: nested lists of strings."""
import re

_TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')


def parse(text):
    stack, cur = [], []
    for tok in _TOKEN.findall(text):
        if tok == "(":
            stack.append(cur)
            cur = []
        elif tok == ")":
            done, cur = cur, stack.pop()
            cur.append(done)
        else:
            cur.append(tok[1:-1].replace('\\"', '"').replace("\\\\", "\\") if tok.startswith('"') else tok)
    return cur[0]


def find(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def first(node, name, default=None):
    hits = find(node, name)
    return hits[0][1] if hits and len(hits[0]) > 1 else default


def netlist(path):
    """(components, nets): {ref: {value, footprint, uuid}}, {net name: [(ref, pin), ...]}."""
    root = parse(open(path).read())
    comps = {}
    for c in find(find(root, "components")[0], "comp"):
        comps[first(c, "ref")] = {"value": first(c, "value"), "footprint": first(c, "footprint"),
                                  "uuid": first(c, "tstamps")}
    nets = {}
    for n in find(find(root, "nets")[0], "net"):
        nets[first(n, "name")] = [(first(x, "ref"), first(x, "pin")) for x in find(n, "node")]
    return comps, nets
