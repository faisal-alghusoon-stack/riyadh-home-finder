"""Phase 1: can this data answer the question? Writes reports/phase1_checks.csv and prints it."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pandas as pd
from load_raw import load_rega, load_moj, load_rent, norm_ar

OTHER = {"اخري"}            # 'Other' is not a real district
HOUSES = ["فيلا", "دوبلكس", "دور"]

def real(d):
    """Riyadh city rows with a usable district key."""
    d = d[d.city.eq("الرياض")].copy()
    d["key"] = norm_ar(d.district)
    return d

def fill(d, cols):
    return {c: (d[c].gt(0) if c != "district" else d[c].notna()).mean() for c in cols}

def districts_30(d, count):
    d = d[d.key.notna() & ~d.key.isin(OTHER)]
    s = d.groupby("key")[count].sum() if count else d.groupby("key").size()
    return int((s >= 30).sum())

def main():
    r, m = real(load_rega()), real(load_moj())
    rows = []
    for src, d, cols, cnt in [("REGA", r, ["value", "area"], "n"), ("MOJ", m, ["price", "area"], None)]:
        base = set(d[d.period.eq("2024-Q1")].key.dropna())
        for p, g in d.groupby("period"):
            f = fill(g, cols + ["district"])
            apt = g[g.ptype.eq("شقة")]
            rows.append(dict(source=src, period=p, rows=len(g), sales=int(g.n.sum()) if cnt else len(g),
                district_filled=f["district"], price_filled=f[cols[0]], area_filled=f["area"],
                districts_30plus=districts_30(g, cnt), apartment_districts_30plus=districts_30(apt, cnt),
                house_districts_30plus=districts_30(g[g.ptype.isin(HOUSES)], cnt),
                names_match_2024Q1=len(set(g.key.dropna()) & base) / len(base), type_filled=g.ptype.notna().mean()))
    a = real(load_rent()); a = a[a.ptype.eq("شقة")]; base = set(a[a.period.eq("2025-Q1")].key.dropna())      # apartment rents, added later
    for p, g in a.groupby("period"):
        rows.append(dict(source="REGA rents", period=p, rows=len(g), sales=int(g.n.sum()), district_filled=g.district.notna().mean(), price_filled=g.rent_m2.gt(0).mean(), area_filled=g.rent.gt(0).mean(),
            districts_30plus=districts_30(g, "n"), apartment_districts_30plus=districts_30(g, "n"), names_match_2024Q1=len(set(g.key.dropna()) & base) / len(base), type_filled=g.ptype.notna().mean()))
    t = pd.DataFrame(rows).round(3).rename(columns={"sales": "sales_or_contracts", "names_match_2024Q1": "names_match_first_quarter"})
    t.to_csv("reports/phase1_checks.csv", index=False)
    print(t.to_string(index=False))

    half = lambda d, y: d[d.period.isin([f"{y}-Q1", f"{y}-Q2"])]
    for label, types in [("apartments", ["شقة"]), ("houses (villa+duplex+floor)", HOUSES)]:
        x = r[r.ptype.isin(types) & r.key.notna() & ~r.key.isin(OTHER)]
        a, b = (half(x, y).groupby("key").n.sum() for y in (2024, 2025))
        both = sorted(set(a[a >= 30].index) & set(b[b >= 30].index))
        print(f"{label}: H1 2024 {int((a>=30).sum())} districts with 30+, H1 2025 {int((b>=30).sum())}, both {len(both)};"
              f" share of H1 2025 sales covered {b[both].sum()/b.sum():.0%}")

if __name__ == "__main__":
    main()
