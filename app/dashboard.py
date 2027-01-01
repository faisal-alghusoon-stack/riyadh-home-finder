"""Riyadh home prices dashboard. Run: streamlit run app/dashboard.py"""
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
INK, MUTED, GRID, SOFT = "#191919", "#666666", "#E6E8E7", "#B9C2BF"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
FONT = "Inter, 'Segoe UI', 'Geeza Pro', 'Noto Naskh Arabic', Arial, sans-serif"

st.set_page_config(page_title="Riyadh home prices", page_icon="🏙️", layout="wide")
st.markdown("""<style>.block-container{padding-top:2.6rem;max-width:1240px}
[data-testid="stMetric"]{background:#F4F6F5;border-radius:10px;padding:14px 16px}</style>""", unsafe_allow_html=True)

@st.cache_data
def load():
    c = ROOT / "data/clean"
    q, s = pd.read_csv(c / "district_quarter.csv"), pd.read_csv(c / "district_summary.csv")
    for d in (q, s): d["label"] = d.district_en + " · " + d.district_ar
    return q, s

def style(fig, height):
    fig.update_layout(height=height, margin=dict(l=8, r=16, t=10, b=8), plot_bgcolor="white", paper_bgcolor="white",
        font=dict(family=FONT, size=13, color=INK), legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
        hoverlabel=dict(bgcolor="white", font=dict(family=FONT, color=INK)))
    fig.update_xaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED, title_font_color=MUTED)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED, title_font_color=MUTED)
    return fig

def pooled(d): return d.total_value_sar.sum() / d.total_area_m2.sum() if len(d) else float("nan")
def nice(p): return f"Q{p[-1]} {p[:4]}"

quarters, summary = load()
st.title("Riyadh home prices by district")
st.caption("Recorded sales from REGA open data, Q1 2024 to Q3 2025. Prices are area-weighted averages in SAR per m², not medians.")

f1, f2, f3 = st.columns([1.1, 1.7, 2.6])
ptype = f1.segmented_control("Property type", ["Apartment", "House"], default="Apartment", key="ptype") or "Apartment"
q, s = quarters[quarters.property_type.eq(ptype)], summary[summary.property_type.eq(ptype)]
periods = sorted(quarters.period.unique())
start, end = f2.select_slider("Period", periods, value=("2024-Q1", "2025-Q2"), format_func=nice, key="period")
order = s.sort_values(["value_rank", "sales_h1_2025"], ascending=[True, False]).label.tolist()
chosen = f3.multiselect("Districts (up to 5)", order, max_selections=5, key=f"districts_{ptype}", placeholder="All Riyadh. Pick districts to compare")
if end == "2025-Q3":
    st.warning("Q3 2025 appears to hold only about one month of sales. It is shown with open markers and is never used in growth figures.")
if ptype == "House":
    st.info("Houses combine villas, duplexes and floors, because REGA only separated them from 2025. Treat house results as less certain than apartments.")

now = q[q.period.between(start, end)]
focus = now[now.label.isin(chosen)] if chosen else now
sf = s[s.label.isin(chosen)] if chosen else s
a, b = (sf[["sales_h1_2024", "price_m2_h1_2024", "avg_size_h1_2024"]], sf[["sales_h1_2025", "price_m2_h1_2025", "avg_size_h1_2025"]])
def half_price(x):
    x = x.dropna(); area = x.iloc[:, 0] * x.iloc[:, 2]
    return (x.iloc[:, 1] * area).sum() / area.sum() if len(x) else float("nan")
change = (half_price(b) / half_price(a) - 1) * 100
m = st.columns(4)
m[0].metric("Average price per m²", "No sales" if focus.empty else f"SAR {pooled(focus):,.0f}")
m[1].metric("Recorded sales", f"{focus.sales.sum():,.0f}")
m[2].metric("Average home size", "No sales" if focus.empty else f"{focus.total_area_m2.sum() / focus.sales.sum():,.0f} m²")
m[3].metric("Price change, H1 2024 to H1 2025", "Not enough data" if pd.isna(change) else f"{change:+.1f}%",
            help="Fixed comparison of matching half-years. It does not follow the period filter. It also moves when sales shift between districts.")
st.caption(("Selected districts combined" if chosen else "All Riyadh districts combined") + f", {nice(start)} to {nice(end)}.")
if not chosen:
    w = s[s.enough_sales]; area = w.sales_h1_2024 * w.avg_size_h1_2024
    same = ((w.price_m2_h1_2025 * area).sum() / (w.price_m2_h1_2024 * area).sum() - 1) * 100
    st.markdown(f"**Why the headline understates local change:** with the 2024 mix of districts held fixed, prices changed **{same:+.1f}%** "
                f"across {len(w)} districts. The city average changed {change:+.1f}%, {'largely' if ptype == 'Apartment' else 'partly'} because more sales took place in cheaper districts.")

left, right = st.columns(2, gap="large")
with left:
    st.subheader("Price trend")
    fig = go.Figure()
    def line(d, name, color, width=2):
        d = d.sort_values("period"); part = d.period.eq("2025-Q3")
        fig.add_scatter(x=d.period.map(nice), y=d.price_m2, name=name, mode="lines+markers", line=dict(color=color, width=width),
            marker=dict(size=9, color=["white" if p else color for p in part], line=dict(color=color, width=2)), customdata=d.sales,
            hovertemplate="%{y:,.0f} SAR/m², %{customdata:,} sales<extra>" + name + "</extra>")
    city = now.groupby("period", as_index=False)[["sales", "total_value_sar", "total_area_m2"]].sum()
    city["price_m2"] = city.total_value_sar / city.total_area_m2
    line(city, "All Riyadh", "#7B8582" if chosen else "#0B6E5F")
    for i, name in enumerate(chosen): line(now[now.label.eq(name) & now.sales.ge(10)], name, SERIES[i])
    fig.update_xaxes(categoryorder="array", categoryarray=[nice(p) for p in periods if start <= p <= end])
    fig.update_yaxes(title="SAR per m²", tickformat=",", rangemode="tozero"); fig.update_layout(hovermode="x unified")
    st.plotly_chart(style(fig, 400))
    st.caption("District quarters with fewer than 10 sales are not drawn.")

with right:
    st.subheader("Price versus growth")
    e = s[s.like_for_like]; fig = go.Figure()
    def dots(d, name, color, size=10, text=False):
        fig.add_scatter(x=d.price_m2_h1_2025, y=d.price_change_pct, mode="markers+text" if text else "markers", name=name,
            text=d.district_en if text else None, textposition="top center", textfont=dict(color=INK, size=12),
            marker=dict(size=size, color=color, line=dict(color="white", width=2)), customdata=d[["label", "sales_h1_2025"]],
            hovertemplate="<b>%{customdata[0]}</b><br>%{x:,.0f} SAR/m²<br>%{y:+.1f}% in one year<br>%{customdata[1]:,} sales in H1 2025<extra></extra>", showlegend=False)
    dots(e[~e.label.isin(chosen)], "Districts", SOFT if chosen else "#0B6E5F", text=False)
    for i, name in enumerate(chosen): dots(e[e.label.eq(name)], name, SERIES[i], 13, True)
    fig.add_vline(x=e.price_m2_h1_2025.median(), line=dict(color=MUTED, dash="dot", width=1))
    fig.add_hline(y=e.price_change_pct.median(), line=dict(color=MUTED, dash="dot", width=1))
    fig.update_xaxes(title="Price in H1 2025 (SAR per m²)", tickformat=","); fig.update_yaxes(title="Price change, H1 2024 to H1 2025", ticksuffix="%")
    st.plotly_chart(style(fig, 400))
    missing = [c.split(" · ")[0] for c in chosen if c not in set(e.label)]
    st.caption(f"{len(e)} districts with 30+ sales in both half-years and similar home sizes. Dotted lines mark the middle district."
               + (f" Not shown: {', '.join(missing)}." if missing else ""))

st.subheader("District comparison")
measures = {"Value score": ("value_score", "ranked", False, ".1f", ""), "Fastest price growth": ("price_change_pct", "like_for_like", False, "+.1f", "%"),
            "Lowest price per m²": ("price_m2_h1_2025", "enough_sales", True, ",.0f", ""), "Most sales": ("sales_h1_2025", "enough_sales", False, ",.0f", "")}
pick = st.segmented_control("Rank by", list(measures), default="Value score", key="rank_by") or "Value score"
col, need, asc, fmt, suf = measures[pick]
elig = s[s[need]].sort_values(col, ascending=asc); top = elig.head(15).iloc[::-1]
fig = go.Figure(go.Bar(x=top[col], y=top.label, orientation="h", marker=dict(color=[SERIES[chosen.index(l)] if l in chosen else "#0B6E5F" for l in top.label], cornerradius=4),
    text=[f"{v:{fmt}}{suf}" for v in top[col]], textposition="outside", textfont_color=INK, cliponaxis=False,
    customdata=top[["price_m2_h1_2025", "sales_h1_2025", "price_change_pct"]],
    hovertemplate="<b>%{y}</b><br>%{customdata[0]:,.0f} SAR/m²<br>%{customdata[1]:,} sales in H1 2025<br>%{customdata[2]:+.1f}% in one year<extra></extra>"))
fig.update_xaxes(showgrid=False, showticklabels=False); fig.update_layout(bargap=.35); style(fig, 520); fig.update_yaxes(tickfont_color=INK, showgrid=False)
st.plotly_chart(fig)
st.caption("H1 2025 figures, top 15. Districts with fewer than 30 sales in either half-year are left out. Value score = 50% low price, 25% many sales, "
           "25% steady price. It does not measure location, services or building quality.")

with st.expander("All districts, including those left out of rankings"):
    t = (s[s.label.isin(chosen)] if chosen else s).sort_values(["value_rank", "sales_h1_2025"], ascending=[True, False])
    st.dataframe(pd.DataFrame({"District": t.district_en, "الحي": t.district_ar, "Value rank": t.value_rank, "Price H1 2025 (SAR/m²)": t.price_m2_h1_2025.round(),
        "Change (%)": t.price_change_pct.round(1), "Sales H1 2024": t.sales_h1_2024, "Sales H1 2025": t.sales_h1_2025, "Price variation (%)": t.price_variation_pct.round(1),
        "Fewer than 30 sales": ~t.enough_sales, "Home sizes changed 20%+": t.enough_sales & ~t.like_for_like}), hide_index=True, width="stretch")
st.caption("Source: Real Estate General Authority (REGA), KSA Open Data License, via github.com/civillizard/Saudi-Real-Estate-Data. "
           "Independent student analysis, not an official publication, a forecast or investment advice.")
