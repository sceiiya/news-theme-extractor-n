"""Compare paired visual roles after measuring both documents at the same width."""
import argparse
import json
from pathlib import Path


def compare(reference, imported, pairs, tolerance=3):
    if reference["width"] != imported["width"] or not pairs:
        raise ValueError("Use matching viewport widths and at least one pair")
    problems = []
    if reference.get("truncated") or imported.get("truncated"):
        problems.append("Measurement truncated. Review missing regions separately.")
    if imported.get("overflow", 0) > tolerance:
        problems.append("Horizontal overflow on import")
    for key in ("email", "home", "signup"):
        if reference["footer"][key] != imported["footer"][key]:
            problems.append(f"Footer {key} changed")
    for label, pair in pairs.items():
        if not isinstance(pair,list) or len(pair)!=2 or any(type(i) is not int or i<0 for i in pair):
            raise ValueError(f"Invalid pair for {label}")
        try:
            a, b = reference["blocks"][pair[0]], imported["blocks"][pair[1]]
        except IndexError:
            problems.append(f"{label} is missing")
            continue
        for i, key in enumerate(("left", "top", "width", "height")):
            if abs(a["box"][i]-b["box"][i]) > tolerance:
                problems.append(f'{label} {key} changed from {a["box"][i]} to {b["box"][i]} px')
        for key in ("display","direction","wrap","underline","radius","shadow","transform","padding","size","weight","background","color","tracks","gap","fit","line","font","pseudo"):
            if a.get(key) != b.get(key):
                problems.append(f"{label} {key} changed")
        for edge, x, y in zip(("top","right","bottom","left"),a["borders"],b["borders"]):
            if x!=y and (x[0]!="0px" or y[0]!="0px"):
                problems.append(f"{label} {edge} border changed")
    return problems


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("reference","imported","pairs"):
        parser.add_argument(arg,type=Path)
    args = parser.parse_args()
    report = compare(*(json.loads(p.read_text(encoding="utf-8")) for p in (args.reference,args.imported,args.pairs)))
    print(json.dumps(report,indent=2))
    raise SystemExit(bool(report))
