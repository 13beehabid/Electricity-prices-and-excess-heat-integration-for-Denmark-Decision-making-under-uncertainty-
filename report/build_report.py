"""Build the explanatory PDF report for the repository."""
import os
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle,
                                PageBreak, KeepTogether)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "report", "District_heating_risk_analysis_report.pdf")

pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVI", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")

TEAL = colors.HexColor("#2A6478")
INK = colors.HexColor("#191919")
MUTED = colors.HexColor("#555555")
LIGHT = colors.HexColor("#EEF3F5")

S = {
    "title": ParagraphStyle("title", fontName="DVB", fontSize=20, leading=25, textColor=INK, spaceAfter=6),
    "subtitle": ParagraphStyle("subtitle", fontName="DV", fontSize=11.5, leading=15, textColor=TEAL, spaceAfter=4),
    "meta": ParagraphStyle("meta", fontName="DV", fontSize=9, leading=12, textColor=MUTED, spaceAfter=14),
    "h1": ParagraphStyle("h1", fontName="DVB", fontSize=14, leading=18, textColor=TEAL, spaceBefore=12, spaceAfter=6, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="DVB", fontSize=11, leading=14, textColor=INK, spaceBefore=8, spaceAfter=4, keepWithNext=1),
    "body": ParagraphStyle("body", fontName="DV", fontSize=9.6, leading=13.6, textColor=INK, spaceAfter=6, alignment=TA_LEFT),
    "bullet": ParagraphStyle("bullet", fontName="DV", fontSize=9.6, leading=13.6, textColor=INK, leftIndent=12,
                             bulletIndent=2, spaceAfter=3),
    "caption": ParagraphStyle("caption", fontName="DVI", fontSize=8.5, leading=11, textColor=MUTED, spaceAfter=8),
    "howto": ParagraphStyle("howto", fontName="DV", fontSize=9, leading=12.6, textColor=INK),
    "ref": ParagraphStyle("ref", fontName="DV", fontSize=8.6, leading=11.8, textColor=INK, leftIndent=14,
                          firstLineIndent=-14, spaceAfter=4),
    "cell": ParagraphStyle("cell", fontName="DV", fontSize=8.5, leading=11, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="DVB", fontSize=8.5, leading=11, textColor=INK),
}

REPO = "https://github.com/13beehabid/district-heating-risk-analysis"


def link(url, text=None):
    return f'<link href="{url}" color="#2A6478"><u>{text or url}</u></link>'


def P(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items):
    return [Paragraph(t, S["bullet"], bulletText="•") for t in items]


def fig(path, caption, width=16.5 * cm):
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(path).getSize()
    img = Image(path, width=width, height=width * ih / iw)
    return KeepTogether([img, Spacer(1, 3), P(caption, "caption")])


def howto(title, text):
    t = Table([[Paragraph(f"<b>{title}</b><br/>{text}", S["howto"])]], colWidths=[16.5 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT),
                           ("LINEBEFORE", (0, 0), (0, -1), 3, TEAL),
                           ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return KeepTogether([t, Spacer(1, 8)])


def table(rows, widths, header=True, keep=True):
    data = [[Paragraph(str(c), S["cellb" if (header and i == 0) else "cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), LIGHT))
    t.setStyle(TableStyle(st))
    return KeepTogether([t, Spacer(1, 8)]) if keep else t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(2 * cm, 1.2 * cm, "Hamza Abid · District heating and electricity prices: risk analysis under uncertainty")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    prices = pd.read_csv(os.path.join(ROOT, "01_price_data", "results", "price_statistics.csv"))
    heat = pd.read_csv(os.path.join(ROOT, "02_excess_heat", "results", "summary_heat.csv"))
    h2 = pd.read_csv(os.path.join(ROOT, "03_hydrogen_lcoh", "results", "summary.csv"))
    conv, lt = heat.iloc[0], heat.iloc[1]
    h3 = h2[h2.rate == 0.03].set_index("case")

    s = []
    # ---------------- Cover and summary ----------------
    s += [P("District heating and electricity prices: risk analysis under uncertainty", "title"),
          P("Monte Carlo and Sobol analysis of heat pump economics, electrolyser excess heat and North Sea hydrogen, "
            "built on hourly Danish market and weather data 2019 to 2025", "subtitle"),
          P(f"Hamza Abid, energy analyst, PhD in energy planning (Aalborg University) · November 2026 · "
            f"Code and data: {link(REPO)}", "meta")]

    s.append(P("Summary", "h1"))
    s.append(P("Danish district heating is moving from fuels to electricity. Large heat pumps, electric boilers and "
               "surplus heat from new industries such as hydrogen production are replacing biomass and gas. That ties "
               "the cost of heat to hourly electricity prices, and makes investment decisions depend on things nobody "
               "knows for certain: price levels, weather, technology costs and how long a partner's plant will run. "
               "This report shows how to put numbers on that uncertainty and what the numbers say."))
    s += bullets([
        "<b>Electricity prices.</b> DK2 prices have settled at 70 to 83 EUR/MWh since the 2022 crisis, about twice the "
        "2019-2020 level. The bigger change is volatility: the average gap between the highest and lowest price in a day "
        "rose from about 30 to over 100 EUR/MWh, and prices are negative 230 to 275 hours a year.",
        f"<b>Excess heat from electrolysis.</b> A low-temperature district heating network can afford to pay about "
        f"{lt.breakeven_P50:.0f} EUR/MWh for the heat at the median (P10 to P90: {lt.breakeven_P10:.0f} to "
        f"{lt.breakeven_P90:.0f} EUR/MWh). A conventional network that needs a booster heat pump usually cannot afford "
        f"anything (median {conv.breakeven_P50:.0f} EUR/MWh). About a quarter of the heat cannot be used in summer.",
        "<b>The main risk drivers are design and contract choices, not prices.</b> Distance between the electrolyser and the "
        "network explains the largest share of the uncertainty. For a conventional network, the second largest is how long "
        "the electrolyser keeps running.",
        f"<b>North Sea hydrogen.</b> HVDC with onshore electrolysis is the cheapest pathway in "
        f"{h3.loc['P1 cheapest (share of draws)', 'mean']*100:.0f}% of 20,000 simulated futures. Offshore wind capex drives "
        f"the cost level, while the pathway choice depends on platform cost, HVDC losses and cable cost.",
    ])

    s.append(P("What this builds on", "h1"))
    s.append(P("The analysis extends my PhD work on integrating large-scale offshore wind into energy systems, with the "
               "Danish North Sea energy hubs as the case. In the thesis and the papers below, I used EnergyPLAN and "
               "techno-economic models with scenarios and one-at-a-time sensitivity analysis. This report adds what those "
               "studies left open: probabilistic risk analysis, global sensitivity analysis and real hourly market data, "
               "with district heating as the focus."))
    s.append(table([
        ["Work", "What this report takes from it"],
        [f"PhD thesis: <i>Large-scale integration of offshore wind power in energy systems: a case of the Danish North Sea "
         f"energy hubs</i>. Aalborg University, 2025. {link('https://vbn.aau.dk/en/persons/hamzaa/', 'VBN profile')}",
         "Overall research question, energy hub pathways and the system perspective on excess heat."],
        [f"Abid et al. (2026). The future of Danish offshore wind: integration and export strategies for energy hubs in the "
         f"North Sea. <i>Smart Energy</i> 21, 100224. {link('https://doi.org/10.1016/j.segy.2025.100224', 'doi.org/10.1016/j.segy.2025.100224')}",
         "Part 3 rebuilds its hydrogen cost model and inputs (Table 1). Part 2 extends its excess-heat sensitivity "
         "(Fig. 9) to the district heating network's side."],
        [f"Abid et al. (2025). Standalone and system-level perspectives on hydrogen-based sustainable aviation fuel pathways "
         f"for Denmark. <i>Energy</i> 320, 135450. {link('https://doi.org/10.1016/j.energy.2025.135450', 'doi.org/10.1016/j.energy.2025.135450')}",
         "Standalone versus system-level costing, and the electrolyser and heat recovery assumptions."],
        [f"Abid et al. (2025). Comparative assessment of future hydrogen demand potentials in a decarbonised European energy "
         f"system. <i>International Journal of Hydrogen Energy</i> 122, 82-96. "
         f"{link('https://doi.org/10.1016/j.ijhydene.2025.03.362', 'doi.org/10.1016/j.ijhydene.2025.03.362')}",
         "Context for why large-scale electrolysis, and therefore its excess heat, is relevant."],
        [f"IRENA and Aalborg University (2023). Renewable energy solutions for heating systems in Mongolia: developing a "
         f"strategic heating plan. {link('https://www.irena.org/Publications/2023/Aug/Renewable-Energy-Solutions-for-Heating-Systems-in-Mongolia', 'irena.org')}",
         "District heating planning experience: demand profiles, heat sources and decarbonisation options."],
    ], [9.2 * cm, 7.3 * cm], keep=False))

    # ---------------- Methods ----------------
    s.append(P("How the analysis works", "h1"))
    s.append(P("A normal cost calculation uses one value for every input and gives one answer. Real decisions face "
               "ranges: electricity prices, equipment costs and the weather are not known in advance. The methods below "
               "turn those ranges into probabilities."))
    s.append(P("Monte Carlo simulation", "h2"))
    s.append(P("Each uncertain input gets a range: a lowest, a most likely and a highest value (a triangular "
               "distribution). The model then draws one value for every input at the same time, calculates the result, and "
               "repeats this thousands of times. Each draw is one possible future. Sorting all the results shows how likely "
               "each outcome is. Latin Hypercube sampling spreads the draws evenly across every range, so the extremes are "
               "covered without needing millions of runs."))
    s.append(P("P10, P50 and P90", "h2"))
    s.append(P("After sorting the results from best to worst: <b>P10</b> is the value with 10% of futures below it, "
               "<b>P50</b> is the median, and <b>P90</b> is the value with 90% of futures below it. For a cost, P90 is a "
               "cautious planning value, since only one future in ten is worse. It is the same idea as P50 and P90 energy "
               "yield in wind project finance."))
    s.append(P("Sobol sensitivity analysis", "h2"))
    s.append(P("The Sobol index answers one question: if one input were known exactly, how much of the spread in the result "
               "would disappear? An index of 0.70 means 70% of the uncertainty comes from that input. It varies all inputs "
               "together across their full ranges, so it also picks up inputs that matter only in combination. That makes "
               "it more reliable than a tornado chart, which moves one input at a time around a base case. The practical "
               "use is to show which numbers are worth refining before a decision."))
    s.append(P("Decisions kept separate from uncertainties", "h2"))
    s.append(P("Choices that the decision maker controls, such as the discount rate, the network type or the distance to "
               "the network, are run as scenarios rather than sampled. Mixing them in would blur the line between risk "
               "and choice."))
    s.append(howto("How to read a cumulative probability chart (used in parts 2 and 3)",
                   "The horizontal axis is the result, the vertical axis is the share of futures at or below that result. "
                   "Read across from 0.5 to find the median. A steep curve means a narrow range of outcomes; a flat curve "
                   "means a wide one. A curve further to the left is cheaper (for costs) or less valuable (for values)."))

    # ---------------- Part 1 ----------------
    s.append(P("1. DK2 electricity prices 2019 to 2025", "h1"))
    s.append(P("Hourly day-ahead prices for East Denmark (DK2), summarised through a district heating lens. The heat pump "
               "running cost assumes COP 3.2, a tariff and tax of 15 EUR/MWh on the electricity and 2 EUR/MWh variable "
               "O&amp;M."))
    rows = [["Year", "Mean price (EUR/MWh)", "Negative hours", "Daily spread (EUR/MWh)", "Wind capture ratio",
             "Heat pump running cost (EUR/MWh heat)"]]
    for _, r in prices.iterrows():
        rows.append([int(r.year), f"{r['mean']:.0f}", f"{r.negative_hours:.0f}", f"{r.mean_daily_spread:.0f}",
                     f"{r.wind_capture_ratio:.2f}", f"{r.hp_heat_cost_mean:.0f}"])
    s.append(table(rows, [1.6 * cm, 2.9 * cm, 2.4 * cm, 3.0 * cm, 2.6 * cm, 4.0 * cm]))
    s.append(fig(os.path.join(ROOT, "01_price_data", "figures", "price_duration_curves.png"),
                 "Price duration curves. Each line sorts one year's 8,760 hourly prices from highest to lowest. 2022 sits far "
                 "above the rest. 2023 to 2025 run close together: higher than 2019-2020 in most hours, but with a steeper "
                 "drop to zero and below at the right-hand end."))
    s.append(fig(os.path.join(ROOT, "01_price_data", "figures", "price_metrics_by_year.png"),
                 "Left: hours with negative prices. Middle: wind capture ratio, the average price earned by offshore wind "
                 "divided by the average price (below 1 means wind sells into cheaper hours). Right: average daily gap "
                 "between the highest and lowest price."))
    s.append(P("Key results", "h2"))
    s += bullets([
        "Prices have not returned to the pre-2021 level. The mean has settled at 70 to 83 EUR/MWh since 2022.",
        "Volatility has grown more than the level. Daily spreads of around 100 EUR/MWh and about 250 negative hours a year "
        "raise the value of heat storage, heat pumps that can shift their running hours, and electric boilers for the "
        "cheapest hours.",
        "Windy hours are cheap hours. Offshore wind earns 6 to 22% below the average price. Electricity use that follows "
        "wind, such as an electrolyser, buys power cheaply, and any heat it releases arrives when the network's own heat "
        "pumps are cheap too.",
        "Running a large heat pump costs about 30 EUR/MWh of heat in a normal year, but 72 EUR/MWh in 2022. A "
        "heat-pump-heavy network carries this price risk directly.",
    ])
    s.append(fig(os.path.join(ROOT, "01_price_data", "figures", "heat_pump_heat_cost_monthly.png"),
                 "Monthly mean running cost of heat from a large heat pump. Normal years stay in a band of about 15 to 45 "
                 "EUR/MWh; 2022 peaks near 150 EUR/MWh in August."))

    # ---------------- Part 2 ----------------
    s.append(PageBreak())
    s.append(P("2. What is electrolyser excess heat worth to a district heating network?", "h1"))
    s.append(P("Electrolysers lose about a quarter of their electricity input as 50 to 60 °C heat. That heat is usually "
               "valued from the hydrogen producer's side: sell it, and the cost of hydrogen falls. This part looks at the "
               "same heat from the district heating network's side: hour by hour, what is the heat worth, and what is "
               "the highest price the network can pay and still break even over the investment's life?"))
    s.append(P("Set-up", "h2"))
    s += bullets([
        "A 100 MW electrolyser that follows North Sea offshore wind (real hourly profiles scaled to 4,750 full load hours) "
        "and releases 0.24 MWh of heat per MWh of electricity.",
        "A network with 3,000 GWh annual demand, built hour by hour from Copenhagen temperatures. Must-run production "
        "(waste incineration and similar) is served first.",
        "Two network types. <b>Conventional</b> (80 to 100 °C): a booster heat pump lifts the heat. <b>Low-temperature</b> "
        "(4th generation): the heat goes in directly through a heat exchanger.",
        "Each hour the network takes the heat only if it is cheaper than its alternative, a mix of its own heat pumps and "
        "biomass. The heat pump share rises as the network electrifies.",
        "Real prices, wind and temperature from the same hours, 2019 to 2025. Each of 6,000 Monte Carlo draws builds a "
        "25-year life by resampling those years, with 15 uncertain inputs (costs, efficiencies, distance, price level, "
        "how long the electrolyser runs). Discount rate 4%.",
    ])
    s.append(P("Benchmarks shown in the chart", "h2"))
    s.append(P("<b>Cost of heat from heat pumps and electric boilers, about 30 to 70 EUR/MWh</b>, depending on COP and "
               "electricity prices (Danish Energy Agency technology data; IEA levelised cost of heating). <b>The Danish price "
               "cap on surplus heat</b>: 110 kr/GJ in 2024 (about 53 EUR/MWh) and 95 kr/GJ in 2025 (about 46 EUR/MWh), "
               "set by Forsyningstilsynet. A bill tabled in April 2025 (L 189) removes the cap."))
    s.append(fig(os.path.join(ROOT, "02_excess_heat", "figures", "breakeven_cdf.png"),
                 "Break-even heat price for the two network types across 6,000 futures. Left of the black line, the "
                 "network would need to be paid to take the heat."))
    s.append(table([
        ["", "Conventional network", "Low-temperature network"],
        ["Break-even price P10 / P50 / P90 (EUR/MWh)",
         f"{conv.breakeven_P10:.0f} / {conv.breakeven_P50:.0f} / {abs(conv.breakeven_P90):.0f}",
         f"{lt.breakeven_P10:.0f} / {lt.breakeven_P50:.0f} / {lt.breakeven_P90:.0f}"],
        ["Chance the network can pay anything", f"{conv['P(breakeven > 0)']*100:.0f}%", f"{lt['P(breakeven > 0)']*100:.0f}%"],
        ["Chance it can pay 30 EUR/MWh or more", f"{conv['P(breakeven >= 30)']*100:.0f}%", f"{lt['P(breakeven >= 30)']*100:.0f}%"],
        ["Share of available heat used (median)", f"{conv.heat_used_share_P50*100:.0f}%", f"{lt.heat_used_share_P50*100:.0f}%"],
        ["Cut in hydrogen cost the network can fund, P50 (EUR/kg)", f"{conv.lcoh_credit_P50:.2f}", f"{lt.lcoh_credit_P50:.2f}"],
    ], [7.5 * cm, 4.5 * cm, 4.5 * cm]))
    s.append(fig(os.path.join(ROOT, "02_excess_heat", "figures", "monthly_use_and_distance.png"),
                 "Left: heat available against heat the network can use, by month (conventional network, 2024). From June "
                 "to September must-run production already covers demand. Right: break-even price against distance in the "
                 "base case; a low-temperature network breaks even out to about 11 km."))
    s.append(fig(os.path.join(ROOT, "02_excess_heat", "figures", "sobol_breakeven.png"),
                 "Sobol indices: the share of the uncertainty in the break-even price explained by each input."))
    s.append(P("Key results", "h2"))
    s += bullets([
        "<b>The network type decides the case.</b> In a conventional network the booster heat pump takes most of the value: "
        "it is expensive, runs only when the wind blows, and competes with the network's own heat pumps. In a "
        "low-temperature network the heat is worth something in almost all futures.",
        "<b>The network can pay less than heat costs to produce with its alternatives.</b> Even in a low-temperature network "
        "the break-even price is mostly below 30 to 70 EUR/MWh, and well below the former price cap. The pipe, the heat "
        f"exchanger and the summer surplus take their share. The cut in hydrogen cost the network can fund is about "
        f"{lt.lcoh_credit_P50:.1f} EUR/kg.",
        "<b>A quarter of the heat goes unused.</b> Summer demand is small and must-run waste incineration fills it. Heat "
        "storage could recover part of this; it is not modelled here.",
        "<b>Distance is the main design lever, and electrolyser lifetime is a contract risk.</b> For a conventional network the "
        "network invests in a pipe and booster that depend on someone else's project. Minimum supply terms or shared "
        "investment would address that.",
        "<b>Electrification lowers the value of excess heat.</b> The more heat the network makes with its own heat pumps, "
        "the less the electrolyser heat saves.",
    ])

    # ---------------- Part 3 ----------------
    s.append(P("3. Hydrogen cost from North Sea energy hubs under uncertainty", "h1"))
    s.append(P("This part rebuilds the standalone hydrogen cost model from the North Sea paper and adds Monte Carlo and "
               "Sobol analysis. It compares three ways of bringing North Sea offshore wind to the German border as "
               "hydrogen: <b>P1</b> HVDC to Denmark with onshore electrolysis; <b>P2</b> offshore electrolysis with a "
               "pipeline to Denmark; <b>P3</b> offshore electrolysis with a pipeline straight to Germany. Nine inputs vary "
               "over 20,000 draws, with the paper's Danish Energy Agency ranges where it gives them."))
    s.append(fig(os.path.join(ROOT, "03_hydrogen_lcoh", "figures", "lcoh_cdf.png"),
                 "Cumulative probability of the levelised cost of hydrogen for each pathway, 3% discount rate, hub 100 km "
                 "from shore. The dotted line is the 2.7 EUR/kg break-even export price found at system level in the paper."))
    s.append(table([
        ["Pathway", "P10", "P50", "P90", "Chance at or below 2.7 EUR/kg"],
        ["P1 HVDC + onshore electrolysis", f"{h3.loc['P1','P10']:.2f}", f"{h3.loc['P1','P50']:.2f}", f"{h3.loc['P1','P90']:.2f}",
         f"{h3.loc['P1','P(LCOH <= 2.7)']*100:.0f}%"],
        ["P1 with excess heat sold", f"{h3.loc['P1 + heat sale','P10']:.2f}", f"{h3.loc['P1 + heat sale','P50']:.2f}",
         f"{h3.loc['P1 + heat sale','P90']:.2f}", f"{h3.loc['P1 + heat sale','P(LCOH <= 2.7)']*100:.0f}%"],
        ["P2 offshore electrolysis, pipe to DK", f"{h3.loc['P2','P10']:.2f}", f"{h3.loc['P2','P50']:.2f}", f"{h3.loc['P2','P90']:.2f}",
         f"{h3.loc['P2','P(LCOH <= 2.7)']*100:.0f}%"],
        ["P3 offshore electrolysis, pipe to DE", f"{h3.loc['P3','P10']:.2f}", f"{h3.loc['P3','P50']:.2f}", f"{h3.loc['P3','P90']:.2f}",
         f"{h3.loc['P3','P(LCOH <= 2.7)']*100:.0f}%"],
    ], [6.3 * cm, 2 * cm, 2 * cm, 2 * cm, 4.2 * cm]))
    s.append(fig(os.path.join(ROOT, "03_hydrogen_lcoh", "figures", "sobol_lcoh.png"),
                 "Left: what drives the cost level. Right: what drives the gap between offshore and onshore electrolysis."))
    s.append(fig(os.path.join(ROOT, "03_hydrogen_lcoh", "figures", "crossover_distance.png"),
                 "Distance from shore at which HVDC and a hydrogen pipeline cost the same, across 20,000 futures."))
    s.append(P("Key results", "h2"))
    s += bullets([
        f"<b>The ranking holds.</b> P1 is cheapest in {h3.loc['P1 cheapest (share of draws)','mean']*100:.0f}% of futures "
        f"and P3 in none. The result is almost the same at a 4% discount rate.",
        "<b>The cost level does not.</b> P1 spans about 2.4 to 3.1 EUR/kg between P10 and P90. The median sits above the "
        "deterministic base case because several cost ranges lean upwards.",
        "<b>Different questions have different drivers.</b> Offshore wind capex explains about 70% of the cost level but "
        "almost none of the pathway choice, because it hits all three pathways equally. Where to place the electrolysers "
        "depends on platform cost, HVDC losses and cable cost.",
        "<b>Check against the paper.</b> The rebuilt model matches the published costs to within about 0.1 EUR/kg. Its "
        "break-even distance between HVDC and a pipeline (about 240 km in the base case, median 195 km across futures) is "
        "shorter than the roughly 350 km reported, which points to assumptions in the original model not listed in the "
        "paper's input table.",
    ])

    # ---------------- Limitations ----------------
    s.append(P("Limitations", "h1"))
    s += bullets([
        "The district heating network is generic, and its demand is built from temperature rather than measured. A real "
        "case needs the network's own load and production data.",
        "Heat storage, the electrolyser owner's avoided cooling cost and a full capacity-adequacy check are not modelled.",
        "Several input ranges are judgement, not data. Each README lists which ones, and they are easy to change.",
        "Inputs are treated as independent. In practice some costs move together, for example with steel prices and "
        "interest rates.",
        "The models are standalone. System effects such as sector coupling and biomass limits were covered with "
        "EnergyPLAN in the North Sea paper. The same Monte Carlo workflow can wrap a full energy system model such as "
        "Balmorel or EnergyPLAN, with one model run per draw.",
    ])

    # ---------------- References ----------------
    s.append(PageBreak())
    s.append(P("Data sources and references", "h1"))
    s.append(P("Data", "h2"))
    refs_data = [
        f"Energinet, Energi Data Service. Day-ahead prices (Elspotprices) and production and consumption settlement, "
        f"2019-2025. CC BY 4.0. {link('https://www.energidataservice.dk/')}",
        f"Open-Meteo. Historical forecast archive, JMA GSM model, 2 m temperature for Copenhagen. CC BY 4.0. "
        f"{link('https://open-meteo.com/')}",
        f"Public mirror of the two sources above, with original API responses and checksums: github.com/ougasta2/CT4DP. "
        f"{link('https://github.com/ougasta2/CT4DP')}",
        f"Danish Energy Agency. Technology data for renewable fuels. "
        f"{link('https://ens.dk/sites/ens.dk/files/Analyser/technology_data_for_renewable_fuels.pdf', 'ens.dk')}",
        f"Danish Energy Agency. Technology data for generation of electricity and district heating. "
        f"{link('https://ens.dk/en/our-services/projections-and-models/technology-data/technology-data-generation-electricity-and', 'ens.dk')}",
        f"IEA. Levelised cost of heating for air-to-air and air-to-water heat pumps and gas boilers for selected countries, "
        f"and sensitivity to fuel prices, H1 2021 - H1 2022. "
        f"{link('https://www.iea.org/data-and-statistics/charts/levelised-cost-of-heating-for-air-to-air-and-air-to-water-heat-pumps-and-gas-boilers-for-selected-countries-and-sensitivity-to-fuel-prices-h1-2021-h1-2022', 'iea.org')}",
        f"Forsyningstilsynet. Udmelding af prisloft for overskudsvarme for 2024 (110 kr/GJ). "
        f"{link('https://cdn1.gopublic.dk/forsyningstilsynet/Media/638344388429782463/Udmelding%20af%20prisloft%20for%20overskudsvarme%20for%202024.pdf', 'forsyningstilsynet.dk')}",
        f"Forsyningstilsynet. Udmeldelse af prisloft for overskudsvarme for 2025 (95 kr/GJ). "
        f"{link('https://forsyningstilsynet.dk/Media/638660516540345737/Udmeldelse%20af%20prisloft%20for%20overskudsvarme%202025.pdf', 'forsyningstilsynet.dk')}",
        f"Folketinget. L 189: Forslag til lov om ændring af lov om varmeforsyning (ophævelse af prisloft på overskudsvarme), "
        f"tabled 4 April 2025. {link('https://www.ft.dk/samling/20241/lovforslag/L189/bilag/1/3000726.pdf', 'ft.dk')}",
    ]
    s += [P(f"[{i+1}] {t}", "ref") for i, t in enumerate(refs_data)]
    s.append(P("Methods", "h2"))
    refs_m = [
        "McKay MD, Beckman RJ, Conover WJ (1979). A comparison of three methods for selecting values of input variables in "
        "the analysis of output from a computer code. <i>Technometrics</i> 21(2), 239-245.",
        "Sobol IM (2001). Global sensitivity indices for nonlinear mathematical models and their Monte Carlo estimates. "
        "<i>Mathematics and Computers in Simulation</i> 55, 271-280.",
        "Saltelli A et al. (2010). Variance based sensitivity analysis of model output: design and estimator for the total "
        "sensitivity index. <i>Computer Physics Communications</i> 181, 259-270.",
        f"Herman J, Usher W (2017). SALib: an open-source Python library for sensitivity analysis. <i>Journal of Open Source "
        f"Software</i> 2(9), 97. {link('https://salib.readthedocs.io/')}",
        "Pizarro-Alonso A, Ravn H, Münster M (2019). Uncertainties towards a fossil-free system with high integration of "
        "wind energy in long-term planning. <i>Applied Energy</i> 253, 113528. (Global sensitivity and Monte Carlo analysis "
        "with the Balmorel energy system model.)",
    ]
    s += [P(f"[{len(refs_data)+i+1}] {t}", "ref") for i, t in enumerate(refs_m)]
    s.append(P("Own work this report builds on", "h2"))
    refs_own = [
        f"Abid H (2025). <i>Large-scale integration of offshore wind power in energy systems: a case of the Danish North Sea "
        f"energy hubs.</i> PhD thesis, Department of Sustainability and Planning, Aalborg University. Supervisors: Prof. Brian "
        f"Vad Mathiesen, Prof. Poul Alberg Østergaard. {link('https://vbn.aau.dk/en/persons/hamzaa/', 'vbn.aau.dk/en/persons/hamzaa')}",
        f"Abid H, Mathiesen BV, Skov IR, Østergaard PA (2026). The future of Danish offshore wind: integration and export "
        f"strategies for energy hubs in the North Sea. <i>Smart Energy</i> 21, 100224. "
        f"{link('https://doi.org/10.1016/j.segy.2025.100224')}",
        f"Abid H, Skov IR, Mathiesen BV, Østergaard PA (2025). Standalone and system-level perspectives on hydrogen-based "
        f"sustainable aviation fuel pathways for Denmark. <i>Energy</i> 320, 135450. {link('https://doi.org/10.1016/j.energy.2025.135450')}",
        f"Abid H, Østergaard PA, Skov IR, Mathiesen BV (2025). Comparative assessment of future hydrogen demand potentials in "
        f"a decarbonised European energy system. <i>International Journal of Hydrogen Energy</i> 122, 82-96. "
        f"{link('https://doi.org/10.1016/j.ijhydene.2025.03.362')}",
        f"Skov IR, Abid H (2024). <i>Renewable aviation e-SAF catalogue and system impacts.</i> Aalborg University. "
        f"{link('https://vbn.aau.dk/en/publications/renewable-aviation-e-saf-catalogue-and-system-impacts/', 'vbn.aau.dk')}",
        f"IRENA, Aalborg University (Nielsen S, Abid H, Moreno D, Dahl Nielsen F) (2023). <i>Renewable energy solutions for "
        f"heating systems in Mongolia: developing a strategic heating plan.</i> "
        f"{link('https://www.irena.org/Publications/2023/Aug/Renewable-Energy-Solutions-for-Heating-Systems-in-Mongolia', 'irena.org')}",
    ]
    s += [P(f"[{len(refs_data)+len(refs_m)+i+1}] {t}", "ref") for i, t in enumerate(refs_own)]
    s.append(Spacer(1, 10))
    s.append(P(f"Code, data and notebooks for every chart in this report: {link(REPO)}. Contact: thehamza.abid@gmail.com", "meta"))

    doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=2 * cm, title="District heating and electricity prices: risk analysis under uncertainty",
                            author="Hamza Abid")
    doc.build(s, onFirstPage=footer, onLaterPages=footer)
    print(OUT)


if __name__ == "__main__":
    build()
