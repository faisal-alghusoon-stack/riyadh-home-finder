"""Five-slide summary with native, editable PowerPoint charts."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt
from write_reports import context

GREEN, DARK, INK, MUTED, SOFT, ORANGE = (RGBColor.from_string(h) for h in ("0B6E5F", "063F37", "191919", "5C6663", "EAF2F0", "C4561A"))
WHITE = RGBColor(255, 255, 255)

def text(slide, x, y, w, h, runs, size=16, color=INK, bold=False, align=None, anchor=MSO_ANCHOR.TOP, gap=8):
    tf = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(runs if isinstance(runs, list) else [runs]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap); p.alignment = align
        for j, part in enumerate(para.split("**")):
            if part:
                r = p.add_run(); r.text = part; r.font.size, r.font.color.rgb, r.font.bold = Pt(size), color, bold or j % 2 == 1

def card(slide, x, y, w, h, fill=SOFT):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = .05; s.fill.solid(); s.fill.fore_color.rgb = fill; s.line.fill.background(); s.shadow.inherit = False

def bars(slide, x, y, w, h, names, values, fmt, highlight, name):
    d = CategoryChartData(); d.categories = names; d.add_series(name, values)
    frame = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), d); frame.name = name
    c = frame.chart; c.has_legend = c.has_title = False; c.font.size = Pt(14); c.font.color.rgb = INK
    c.value_axis.visible = c.value_axis.has_major_gridlines = False; c.value_axis.minimum_scale = 0
    c.category_axis.reverse_order = True; c.category_axis.format.line.fill.background(); c.category_axis.has_major_gridlines = False
    pl = c.plots[0]; pl.gap_width = 45; pl.has_data_labels = True
    pl.data_labels.number_format, pl.data_labels.number_format_is_linked, pl.data_labels.position = fmt, False, XL_LABEL_POSITION.OUTSIDE_END
    for i, n in enumerate(names):
        f = pl.series[0].points[i].format.fill; f.solid(); f.fore_color.rgb = GREEN if n in highlight else RGBColor.from_string("A9BDB8")

def main():
    c = context(); s = pd.read_csv("data/clean/district_summary.csv").query("property_type == 'Apartment'")
    prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    lay = prs.slide_layouts[5]                      # "Title Only": set the title once, on the layout
    for ph in list(lay.placeholders):
        if ph.placeholder_format.type == 1 or ph.placeholder_format.idx == 0:
            ph.left, ph.top, ph.width, ph.height = Inches(.7), Inches(.5), Inches(11.9), Inches(1.15)
        else: ph._element.getparent().remove(ph._element)
    def new(title, color=INK, notes=""):
        sl = prs.slides.add_slide(lay); tf = sl.shapes.title.text_frame; tf.text = title; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.TOP; tf.margin_left = 0
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT; r = p.runs[0]; r.font.size, r.font.bold, r.font.color.rgb = Pt(34), True, color
        sl.notes_slide.notes_text_frame.text = notes; return sl
    source = "Sources: REGA open data, © OpenStreetMap contributors. Area-weighted averages, districts with 30+ sales in both half-years."

    a = new("Riyadh apartments: start with Al Malqa and An Nada, or Laban on a budget", WHITE, "Lead with the answer. H1 means January to June. Prices are averages per square meter, not medians.")
    a.background.fill.solid(); a.background.fill.fore_color.rgb = DARK
    text(a, .7, 1.95, 11, .9, "Al Malqa and An Nada score highest among districts within 15 km of both downtown and New Murabba. Laban is much cheaper, but on the west side.", 20, RGBColor.from_string("CFE3DE"))
    best = s.set_index("district_en", drop=False).loc[["Al Malqa", "An Nada", "Laban"]]
    for i, r in enumerate(best.itertuples()):
        x = .7 + i * 4.05; card(a, x, 3.1, 3.75, 2.95, GREEN)
        text(a, x + .3, 3.35, 3.2, .5, r.district_en, 20, WHITE, True); text(a, x + .3, 3.85, 3.2, .9, f"SAR {r.price_m2_h1_2025:,.0f}", 38, WHITE, True)
        text(a, x + .3, 4.7, 3.3, 1.2, ["per m², H1 2025", f"{r.sales_h1_2025:,} sales, {r.price_change_pct:+.1f}% in a year", f"{r.km_downtown:.0f} km to downtown, {r.km_growth:.0f} km to growth side"], 15, RGBColor.from_string("E3F0ED"), gap=3)
    text(a, .7, 6.5, 11.9, .4, f"City average: SAR {c['apt_price']} per m². Sources: REGA open data, © OpenStreetMap contributors. Student analysis, not investment advice.", 12, RGBColor.from_string("CFE3DE"))

    b = new("Once location counts, the far-out cheap districts drop out", notes="The first version had no location and picked Ad Dar Al Baida, Tuwaiq and Badr. Distances are straight lines to Al Olaya and to New Murabba. I tested 2,000 random weightings.")
    t = s[s.value_rank.le(10)].sort_values("value_rank")
    text(b, .7, 1.75, 7, .4, "Value score, out of 100", 14, MUTED, True)
    bars(b, .6, 2.05, 7.3, 4.65, t.district_en.tolist(), t.value_score.round(1).tolist(), "0.0", set(best.district_en), "Value score")
    card(b, 8.4, 1.85, 4.2, 4.75)
    text(b, 8.75, 2.15, 3.55, 4.3, ["**How it is scored**", "40% location, 30% low price, 15% number of sales, 15% steady price", "**Too far to rank**", f"{c['n_far']} of {c['n_data']} districts are over 15 km from both downtown and New Murabba, including Tuwaiq and Badr.", "**When weights change**", f"Top 10 in {c['laban_share']} of tests for Laban, {c['nada_share']} for An Nada, {c['malqa_share']} for Al Malqa. Second to fifth are close."], 15, gap=6)
    text(b, .7, 6.85, 11.9, .3, source, 11, MUTED)

    g = s[s.growth_rank.le(10)].sort_values("growth_rank")
    d = new("As Sahafah rose fastest, but An Narjis is the stronger signal", notes="As Sahafah had few sales in H1 2024, so a few new buildings could explain much of the change.")
    text(d, .7, 1.75, 7, .4, "Apartment price change, H1 2024 to H1 2025", 14, MUTED, True)
    bars(d, .6, 2.05, 7.3, 4.65, g.district_en.tolist(), (g.price_change_pct / 100).tolist(), "+0%", {"An Narjis"}, "Price change")
    row = s.set_index("district_en")
    for i, (n, note) in enumerate([("As Sahafah", "Few sales in 2024. New buildings could explain much of the rise."), ("An Narjis", "Over 1,300 sales in both half-years, so the change is better supported.")]):
        y = 1.85 + i * 2.5; card(d, 8.4, y, 4.2, 2.25); r = row.loc[n]
        text(d, 8.75, y + .25, 3.55, 1.9, [f"**{n}: {r.price_change_pct:+.1f}%**", f"{r.sales_h1_2024:,} sales in H1 2024, {r.sales_h1_2025:,} in H1 2025", note], 15, gap=5)
    text(d, .7, 6.85, 11.9, .3, source, 11, MUTED)

    e = new("The city average hides most of the price rise", notes="If more cheap apartments sell, the average falls even while prices rise inside each district.")
    for i, (big, lab) in enumerate([(f"+{c['apt_change']}", "City average price"), (f"+{c['apt_same']}", f"{c['apt_like']} districts, 2024 mix held fixed")]):
        x = .7 + i * 3.15; card(e, x, 1.95, 2.9, 2.1, SOFT if i == 0 else GREEN)
        text(e, x + .25, 2.25, 2.5, .9, big, 40, INK if i == 0 else WHITE, True); text(e, x + .25, 3.2, 2.5, .7, lab, 15, INK if i == 0 else WHITE)
    text(e, .7, 4.45, 6.1, 2.1, [f"**{c['apt_up']} of {c['apt_like']} districts** became more expensive.", f"The plain average of those {c['apt_like']} districts rose {c['plain46']}. A larger share of sales was in cheaper districts, which held it down.", "The data shows this shift but not its cause."], 17)
    text(e, 7.4, 1.95, 5.2, .6, "Share of apartment sales in districts cheaper than the 2024 city average", 14, MUTED, True)
    dd = CategoryChartData(); dd.categories = ["H1 2024", "H1 2025"]; dd.add_series("Share of sales", [float(c["cheap24"][:-1]) / 100, float(c["cheap25"][:-1]) / 100])
    ch = e.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(7.3), Inches(2.6), Inches(5.3), Inches(3.95), dd).chart
    ch.has_legend = ch.has_title = False; ch.font.size = Pt(14); ch.font.color.rgb = INK; ch.value_axis.visible = ch.value_axis.has_major_gridlines = False; ch.value_axis.minimum_scale = 0
    pl = ch.plots[0]; pl.gap_width = 90; pl.has_data_labels = True; pl.data_labels.number_format, pl.data_labels.number_format_is_linked = "0%", False; pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    for i, col in enumerate([RGBColor.from_string("A9BDB8"), GREEN]): f = pl.series[0].points[i].format.fill; f.solid(); f.fore_color.rgb = col
    text(e, .7, 6.85, 11.9, .3, source, 11, MUTED)

    h = new("Use this as a shortlist, then check each home", notes="Be open about what the data cannot show.")
    cols = [("What to do", ["Shortlist Al Malqa and An Nada.", "On a smaller budget, look at Laban.", "Compare three listings with the district average.", "Get an independent valuation."]),
            ("Why trust it", [f"{c['n_apts']} apartment sales in {c['n_data']} districts.", "Apartments, houses and land never mixed.", f"REGA and MOJ prices differ by a typical {c['x_med']} (2023, {c['x_n']} districts).", "At least 30 sales in each half-year."]),
            ("What it can't tell you", ["Anything after mid-2025.", "Driving time, schools, building age or quality.", "Median prices: REGA gives totals only.", f"Future prices. This is one year of change, and An Nada had only {c['nada_s24']} sales in H1 2024."])]
    for i, (head, items) in enumerate(cols):
        x = .7 + i * 4.05; card(h, x, 1.85, 3.75, 4.6, GREEN if i == 0 else SOFT); col = WHITE if i == 0 else INK
        text(h, x + .3, 2.1, 3.2, .5, head, 20, col, True); text(h, x + .3, 2.75, 3.15, 3.5, items, 16, col, gap=12)
    text(h, .7, 6.85, 11.9, .3, "Sources: REGA and Ministry of Justice (MOJ), KSA Open Data License. Locations © OpenStreetMap contributors. Student analysis, not investment advice.", 11, MUTED)
    meta = prs.core_properties; meta.title = "Where to buy an apartment in Riyadh"; meta.author = meta.last_modified_by = "Faisal Alghusoon"
    prs.save("reports/riyadh_homes_summary.pptx")

if __name__ == "__main__":
    main()
