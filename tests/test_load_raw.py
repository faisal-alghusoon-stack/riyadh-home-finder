import sys; sys.path.insert(0, "src")
import pandas as pd
from load_raw import num, norm_ar, rega_period

def test_commas(): assert num(pd.Series(["1,800,000", "NULL"])).tolist()[0] == 1800000
def test_null_is_missing(): assert num(pd.Series(["NULL"])).isna().all()
def test_arabic_spelling(): assert norm_ar(pd.Series(["حي إشبيلية"]))[0] == norm_ar(pd.Series(["اشبيليه"]))[0]
def test_periods():
    f = "x/Sales-transaction-indicators-in-Riyadh-"
    assert [rega_period(f + s + ".csv") for s in ["1st-Q-2024", "3rdQ-2024", "Q1-2026"]] == ["2024-Q1", "2024-Q3", "2026-Q1"]
