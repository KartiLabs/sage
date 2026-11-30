"""Turn kicad-cli ERC/DRC JSON reports into a short Markdown summary (used for the CI job summary)."""
import collections, json, sys

def rows(counter):
    return "\n".join(f"| {n} | {sev} | {typ} |" for (sev, typ), n in counter.most_common())

erc_path, drc_path = sys.argv[1:3]
erc = json.load(open(erc_path))
c = collections.Counter((v["severity"], v["type"]) for s in erc.get("sheets", []) for v in s.get("violations", []))
print(f"## ERC: {sum(c.values())} items\n\n| Count | Severity | Type |\n|---|---|---|\n{rows(c)}\n")

drc = json.load(open(drc_path))
for key, title in [("violations", "DRC"), ("unconnected_items", "Unrouted"), ("schematic_parity", "Schematic parity")]:
    c = collections.Counter((v["severity"], v["type"]) for v in drc.get(key, []))
    print(f"## {title}: {sum(c.values())} items\n\n| Count | Severity | Type |\n|---|---|---|\n{rows(c)}\n")
