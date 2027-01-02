"""Read the raw files into consistent column names. No cleaning rules are applied here."""
import glob, json, re
import pandas as pd

REGA_COLS = {"السنة": "year", "المدينة": "city", "الحي": "district", "نوع العقار": "ptype", "النوع": "ptype",
             "تصنيف العقار": "pclass", "الاستخدام": "pclass", "عدد الصكوك": "n", "عدد الصفقات": "n",
             "مجموع سعر العقار": "value", "قيمة الصفقات": "value", "مجموع قيم الصفقات": "value",
             "المساحة M2": "area", "مجموع المساحات": "area", "متوسط سعر المتر": "avg_ppm",
             "الحد الأعلى لسعر المتر": "max_ppm", "الحد الأدنى لسعر المتر": "min_ppm"}
MOJ_COLS = {"المنطقة": "region", "المدينة": "city", "الحي": "district", "المدينة / الحي": "district",
            "رقم مرجعي": "ref", "الرقم المرجعي للصفقة": "ref", "التاريخ": "date", "تاريخ الصفقة ميلادي": "date",
            "تصنيف العقار": "pclass", "نوع العقار": "ptype", "عدد العقارات": "n_props",
            "السعر بالريال السعودي": "price", "السعر": "price", "المساحة": "area", "سعر المتر المربع": "ppm_given"}

RENT_COLS = {"السنة": "year", "الربع": "quarter", "المدينة": "city", "الحي": "district", "نوع العقار": "ptype", "تصنيف العقار": "pclass",
             "عدد الصفقات": "n", "متوسط الايجار": "rent", "متوسط الايجار لكل متر مربع": "rent_m2"}

def num(s):
    """Turn '1,800,000' into 1800000.0; anything unreadable becomes missing."""
    return pd.to_numeric(s.astype(str).str.replace(",", "").str.strip(), errors="coerce")

def text(s):
    s = s.astype("string").str.replace(r"\s+", " ", regex=True).str.strip()
    return s.mask(s.isin(["", "NULL", "nan"]))

def rega_period(path):
    year = re.search(r"(20\d\d)\.csv$", path).group(1)
    q = re.search(r"Q([1-4])-20|([1-4])(?:st|nd|rd|th)-?Q", path)
    return f"{year}-Q{q.group(1) or q.group(2)}"

def load_rega(folder="data/raw/rega"):
    out = []
    for f in sorted(glob.glob(f"{folder}/Sales-*.csv")):
        d = pd.read_csv(f, encoding="utf-8-sig", dtype=str)
        d.columns = [re.sub(r"\s*(ر\.س|M2)\s*$", "", c.strip()) if "مجموع" in c else c.strip() for c in d]
        d = d[[c for c in d if c in REGA_COLS]].rename(columns=REGA_COLS)
        d["period"] = rega_period(f)
        out.append(d)
    d = pd.concat(out, ignore_index=True)
    for c in ["n", "value", "area", "avg_ppm", "max_ppm", "min_ppm"]: d[c] = num(d[c])
    for c in ["city", "district", "ptype", "pclass"]: d[c] = text(d[c])
    return d

def load_moj(folder="data/raw/moj"):
    out = []
    for f in sorted(glob.glob(f"{folder}/*.csv")):
        d = pd.read_csv(f, encoding="utf-8-sig", dtype=str)
        d.columns = d.columns.str.strip()
        d = d[[c for c in d if c in MOJ_COLS]].rename(columns=MOJ_COLS)
        d["period"] = re.search(r"(\d{4}-Q\d)", f).group(1)
        out.append(d)
    d = pd.concat(out, ignore_index=True)
    for c in ["price", "area", "n_props", "ppm_given"]: d[c] = num(d[c])
    for c in ["region", "city", "district", "ptype", "pclass", "ref", "date"]: d[c] = text(d[c])
    d["district"] = text(d["district"].str.replace(r"^[^/]*/", "", regex=True))
    return d

def load_rent(folder="data/raw/rent"):
    """Yearly rents by district and property type (REGA). Each row is a summary of n rental contracts."""
    out = []
    for f in sorted(glob.glob(f"{folder}/*.csv")):
        d = pd.read_csv(f, encoding="utf-8-sig", dtype=str)
        d.columns = [re.sub(r"\s*ر\.س\s*$", "", c.strip()) for c in d]
        out.append(d[list(RENT_COLS)].rename(columns=RENT_COLS))
    d = pd.concat(out, ignore_index=True)
    d["period"] = d.year.str.strip() + "-Q" + d.quarter.str.strip()
    for c in ["n", "rent", "rent_m2"]: d[c] = num(d[c])
    for c in ["city", "district", "ptype", "pclass"]: d[c] = text(d[c])
    return d

def load_mosques(path="data/raw/places/Mosques-in-Riyadh-with-coordinates.xlsx"):
    """Every mosque in Riyadh with its district and coordinates. The Excel file is used because the CSV version rounds to about 1 km."""
    d = pd.read_excel(path, dtype=str); d.columns = d.columns.str.strip()
    return pd.DataFrame({"district": text(d["الحي"]), "lat": num(d["خط العرض"]), "lon": num(d["خط الطول"])})

def load_metro(path="data/raw/places/Metro-stations-EN.csv"):
    d = pd.read_csv(path, encoding="utf-8-sig"); xy = d["Geographical coordinates"].map(lambda t: json.loads(t)["coordinates"])
    return pd.DataFrame({"line": d["Metro line name"].str.strip(), "stop": d["Sequence of the stops"], "station": d["Station name"].str.strip(),
                         "lat": xy.str[1].round(4), "lon": xy.str[0].round(4)}).sort_values("stop")

def norm_ar(s):
    """Spelling-neutral key for matching Arabic names (alef, ya, ta marbuta, 'hay' prefix)."""
    s = s.astype("string").str.replace(r"[\u064B-\u0652\u0640]", "", regex=True)
    s = s.str.replace(r"^حي\s+", "", regex=True).str.replace(r"[أإآ]", "ا", regex=True)
    return s.str.replace("ى", "ي").str.replace("ة", "ه").str.replace(r"\s+", " ", regex=True).str.strip()
