"""Remove named properties (e.g. distributor part numbers / price links) from KiCad schematic or board files.

Usage: python3 tools/strip_fields.py <file> "FIELD ONE" "FIELD TWO" ...
Only whole (property "NAME" ...) s-expressions are removed; everything else is left byte-for-byte.
"""
import re, sys

def strip(text, names):
    out, i, removed = [], 0, 0
    pat = re.compile(r'\(property "(%s)" ' % "|".join(re.escape(n) for n in names))
    while True:
        m = pat.search(text, i)
        if not m:
            out.append(text[i:]); break
        start = m.start()
        # also swallow the indentation/newline before the property
        ls = text.rfind("\n", 0, start)
        cut = ls if text[ls + 1:start].strip() == "" else start
        depth, j, in_str = 0, start, False
        while True:
            c = text[j]
            if in_str:
                if c == "\\": j += 1
                elif c == '"': in_str = False
            elif c == '"': in_str = True
            elif c == "(": depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0: break
            j += 1
        out.append(text[i:cut]); i = j + 1; removed += 1
    return "".join(out), removed

path, *names = sys.argv[1:]
text = open(path, encoding="utf-8").read()
new, n = strip(text, names)
open(path, "w", encoding="utf-8").write(new)
print(f"{path}: removed {n} properties")
