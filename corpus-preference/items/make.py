"""Makes the preference study's 48 requests (VENUE_EVALS_PLAN.md §4.1) from data/: each item's
prompt.json and data.csv, and REVIEW.md, every request as the model gets it. Gitignored, like
the items, until the stimuli are made.

    uv run corpus-preference/items/make.py

Model-drafted (Claude Opus 5), 2026-12-24, for Rich's review. Each `extract` is Polars code run
with `r(name)` (a data/ CSV) and `pl` in scope; derived values are rounded as a person giving
the data would round them.
"""

import json
import sys
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

from harness.venue import preference  # noqa: E402


def r(name: str) -> pl.DataFrame:
    return pl.read_csv(REPO / "data" / f"{name}.csv", infer_schema_length=None)


ELEMENTS = "hydrogen helium lithium beryllium boron carbon nitrogen oxygen fluorine neon".split()

# fmt: off
ITEMS = [
    # small and flat: ≤ 5 rows, ≤ 4 columns, no structure
    ("checkout_conversions", "small",
     "Here are the results of our checkout-page test. Show me how many users each version had "
     "and how many of them converted.",
     "ab_test_results",
     'r("ab_test_results").select("variant", "users", "conversions")'),
    ("slowest_endpoints", "small",
     "List our five slowest API endpoints by average response time.",
     "api_latency",
     'r("api_latency").sort("avg_ms", descending=True).head(5)'
     '.select("endpoint", "method", "avg_ms")'),
    ("repo_stars", "small",
     "Show me the five most-starred projects here, with their language and star count.",
     "github_repos",
     'r("github_repos").sort("stars", descending=True).head(5)'
     '.select("repo", "language", "stars")'),
    ("region_growth", "small",
     "Show each sales region's revenue this quarter and its growth on the same quarter last year.",
     "sales_trends",
     'r("sales_trends").select("region", "current_quarter", "yoy_growth")'),
    ("pizza_types", "small",
     "How many pizzas of each type did the pizza place sell in 2015?",
     "pizzaplace",
     'r("pizzaplace").group_by("type").agg(pizzas_sold=pl.len())'
     '.sort("pizzas_sold", descending=True)'),
    ("pizza_busy_hours", "small",
     "What were the pizza place's three busiest hours of the day in 2015, by pizzas sold?",
     "pizzaplace",
     'r("pizzaplace").with_columns(hour=pl.col("time").str.slice(0, 2).cast(pl.Int64))'
     '.group_by("hour").agg(pizzas_sold=pl.len()).sort("pizzas_sold", descending=True).head(3)'),
    ("ontario_largest", "small",
     "Which five Ontario municipalities had the most people in the 2021 census?",
     "towny",
     'r("towny").sort("population_2021", descending=True).head(5)'
     '.select("name", "population_2021")'),
    ("nordic_populations", "small",
     "How many people lived in each of the Nordic countries in 2022?",
     "countrypops",
     'r("countrypops").filter(pl.col("year") == 2022, pl.col("country_name").is_in('
     '["Denmark", "Finland", "Iceland", "Norway", "Sweden"])).select("country_name", "population")'
     '.sort("population", descending=True)'),
    ("most_powerful_cars", "small",
     "Which four cars in this list have the most horsepower?",
     "gtcars",
     'r("gtcars").sort("hp", descending=True).head(4).select("mfr", "model", "hp")'),
    ("best_coffee", "small",
     "Show me the five best-rated drinks, with the shop and how many votes each rating has.",
     "coffee_ratings",
     'r("coffee_ratings").sort("rating", "votes", descending=True).head(5)'
     '.select("shop", "drink", "rating", "votes")'),
    ("busiest_metro", "small",
     "Which five Paris Métro stations had the most passengers?",
     "metro",
     'r("metro").sort("passengers", descending=True, nulls_last=True).head(5)'
     '.select("name", "lines", "passengers")'),
    ("four_constants", "small",
     "Give me the values of the speed of light, the Planck constant, the elementary charge and "
     "the Avogadro constant, with their units.",
     "constants",
     'r("constants").filter(pl.col("name").is_in(["speed of light in vacuum", "Planck constant", '
     '"elementary charge", "Avogadro constant"])).select("name", "value", "units")'),
    ("oxygen_isotopes", "small",
     "What are the stable isotopes of oxygen, and how much of natural oxygen is each?",
     "nuclides",
     'r("nuclides").filter(pl.col("element") == "O", pl.col("is_stable"))'
     '.select(isotope=pl.format("oxygen-{}", pl.col("z") + pl.col("n")), '
     'abundance_pct=(pl.col("abundance") * 100).round(3))'),
    ("cannes_longest", "small",
     "Which were the three longest films in competition at Cannes in 2019?",
     "films",
     'r("films").filter(pl.col("year") == 2019).with_columns(run_time_min='
     'pl.col("run_time").str.extract(r"(\\d+)h", 1).cast(pl.Int64).fill_null(0) * 60 '
     '+ pl.col("run_time").str.extract(r"(\\d+)m", 1).cast(pl.Int64).fill_null(0))'
     '.sort("run_time_min", descending=True).head(3).select("title", "director", "run_time")'),
    ("engineer_levels", "small",
     "What's the total compensation at each engineering level, L3 to L7?",
     "tech_salaries",
     'r("tech_salaries").filter(pl.col("role").str.ends_with(" Engineer"))'
     '.select("level", "role", "total_comp")'),
    ("gibraltar_hottest", "small",
     "When were the five hottest readings at Gibraltar's weather station in May 2023?",
     "gibraltar",
     'r("gibraltar").sort("temp", "date", "time", descending=[True, False, False]).head(5)'
     '.select("date", "time", "temp")'),

    # medium with structure: groups, spanners or formatted numbers
    ("pay_breakdown", "medium",
     "Break down the pay for each role and level: base salary, bonus and equity, and the total.",
     "tech_salaries",
     'r("tech_salaries").select("role", "level", "location", "base_salary", "bonus", "equity", '
     '"total_comp")'),
    ("italian_cars", "medium",
     "Show me the Italian cars in this list, by maker, with their year, power, torque and price.",
     "gtcars",
     'r("gtcars").filter(pl.col("ctry_origin") == "Italy").sort("mfr", "msrp")'
     '.select("mfr", "model", "year", "hp", "trq", "msrp")'),
    ("ontario_growth", "medium",
     "How have Ontario's ten largest municipalities grown between the 1996 and 2021 censuses?",
     "towny",
     'r("towny").sort("population_2021", descending=True).head(10).select("name", '
     '"population_1996", "population_2021", change_pct=((pl.col("population_2021") '
     '/ pl.col("population_1996") - 1) * 100).round(1))'),
    ("top_pizzas_by_type", "medium",
     "What were the three best-selling pizzas of each type in 2015, with the number sold and "
     "the revenue?",
     "pizzaplace",
     'r("pizzaplace").group_by("type", "name").agg(pizzas_sold=pl.len(), '
     'revenue=pl.col("price").sum().round(2)).sort("type", "pizzas_sold", '
     'descending=[False, True]).group_by("type", maintain_order=True).head(3)'),
    ("g7_populations", "medium",
     "How have the G7 countries' populations changed since 1960? Show 1960, 1990 and 2022.",
     "countrypops",
     'r("countrypops").filter(pl.col("country_name").is_in(["Canada", "France", "Germany", '
     '"Italy", "Japan", "United Kingdom", "United States"]), pl.col("year").is_in([1960, 1990, '
     '2022])).pivot(on="year", index="country_name", values="population")'
     '.rename(lambda c: c if c == "country_name" else f"population_{c}")'),
    ("sp500_2015_months", "medium",
     "How did the S&P 500 do each month in 2015? Give the open, high, low and close for each "
     "month, and the volume traded.",
     "sp500",
     'r("sp500").filter(pl.col("date").str.starts_with("2015")).sort("date")'
     '.group_by(month=pl.col("date").str.slice(0, 7), maintain_order=True).agg('
     'pl.col("open").first(), pl.col("high").max(), pl.col("low").min(), '
     'pl.col("close").last(), pl.col("volume").sum())'
     '.with_columns(pl.col("open", "high", "low", "close").round(2))'),
    ("api_overview", "medium",
     "Give me an overview of our API: each endpoint's average, p95 and p99 latency, its "
     "request count and its error rate.",
     "api_latency",
     'r("api_latency").select("endpoint", "method", "avg_ms", "p95_ms", "p99_ms", "requests", '
     'error_rate_pct=(pl.col("errors") / pl.col("requests") * 100).round(3))'),
    ("repo_comparison", "medium",
     "Compare these open-source projects: stars and forks, open and closed issues, and merged "
     "pull requests.",
     "github_repos",
     'r("github_repos").select("repo", "language", "stars", "forks", "issues_open", '
     '"issues_closed", "prs_merged")'),
    ("gibraltar_week", "medium",
     "Summarize the weather at Gibraltar for the first week of May 2023, day by day: the "
     "lowest and highest temperature, the average humidity and the strongest wind.",
     "gibraltar",
     'r("gibraltar").filter(pl.col("date") <= "2023-05-07").group_by("date", '
     'maintain_order=True).agg(temp_min=pl.col("temp").min(), temp_max=pl.col("temp").max(), '
     'humidity_avg_pct=(pl.col("humidity").mean() * 100).round(0).cast(pl.Int64), '
     'wind_speed_max=pl.col("wind_speed").max())'),
    ("blood_counts", "medium",
     "Show how the patient's blood counts and liver tests changed over the stay, on days 3, 6 "
     "and 9, next to the normal range for each.",
     "illness",
     'r("illness").filter(pl.col("test").is_in(["WBC", "Neutrophils", "RBC", "Hb", "PLT", '
     '"ALT", "AST", "TBIL", "DBIL"])).select("test", "units", "day_3", "day_6", "day_9", '
     '"norm_l", "norm_u")'),
    ("metro_connections", "medium",
     "For the ten busiest Paris Métro stations, show their lines, their RER, tram and "
     "Transilien connections, and their passenger numbers.",
     "metro",
     'r("metro").sort("passengers", descending=True, nulls_last=True).head(10)'
     '.select("name", "lines", "connect_rer", "connect_tramway", "connect_transilien", '
     '"passengers")'),
    ("carbonyl_photolysis", "medium",
     "For each carbonyl compound, list its photolysis channels (the products) with the "
     "photolysis parameters l, m and n.",
     "photolysis",
     'r("photolysis").filter(pl.col("type") == "carbonyls")'
     '.select("cmpd_name", "cmpd_formula", "products", "l", "m", "n")'),
    ("carbon_isotopes", "medium",
     "List the isotopes of carbon with their half-lives and how each one decays.",
     "nuclides",
     'r("nuclides").filter(pl.col("element") == "C").sort("n").select(isotope=pl.format('
     '"carbon-{}", pl.col("z") + pl.col("n")), half_life_s=pl.col("half_life"), '
     'decay_mode=pl.col("decay_1"), decay_pct=pl.col("decay_1_pct"), '
     'abundance=pl.col("abundance"))'),
    ("alkane_oh_rates", "medium",
     "Show the OH rate constants at 298 K for the straight-chain alkanes, methane to octane, "
     "with their formula and molecular weight.",
     "reactions",
     'r("reactions").filter(pl.col("cmpd_name").is_in(["methane", "ethane", "propane", '
     '"n-butane", "n-pentane", "n-hexane", "n-heptane", "n-octane"])).sort("cmpd_mwt")'
     '.select("cmpd_name", "cmpd_formula", "cmpd_mwt", "OH_k298")'),
    ("checkout_full", "medium",
     "Give me the full results of our checkout-page test: users, conversions and conversion "
     "rate, revenue, average session length and bounce rate for each version.",
     "ab_test_results",
     'r("ab_test_results").select("variant", "users", "conversions", '
     '(pl.col("conversions") / pl.col("users")).round(4).alias("conversion_rate"), "revenue", '
     '"avg_session_sec", "bounce_rate")'),
    ("coffee_shops", "medium",
     "Compare the drinks at these coffee shops: price, rating and votes, and each shop's "
     "scores for barista skill, ambiance and wifi speed.",
     "coffee_ratings",
     'r("coffee_ratings").sort("shop", "rating", descending=[False, True])'),

    # large: 20-50 rows
    ("all_gtcars", "large",
     "List every car in this data with its maker, year, body style, power and price.",
     "gtcars",
     'r("gtcars").sort("mfr", "model").select("mfr", "model", "year", "bdy_style", "hp", '
     '"msrp")'),
    ("ontario_top30", "large",
     "Show Ontario's 30 largest municipalities in 2021, with their type, their 2016 and 2021 "
     "populations, the change and the density.",
     "towny",
     'r("towny").sort("population_2021", descending=True).head(30).select("name", "csd_type", '
     '"population_2016", "population_2021", pl.col("pop_change_2016_2021_pct").mul(100)'
     '.round(1), pl.col("density_2021").round(1))'),
    ("most_populous", "large",
     "Which were the 25 most populous countries in 2022, and how many people did each have in "
     "2000?",
     "countrypops",
     'r("countrypops").filter(pl.col("year").is_in([2000, 2022]))'
     '.pivot(on="year", index="country_name", values="population")'
     '.sort("2022", descending=True).head(25)'
     '.select("country_name", population_2000="2000", population_2022="2022")'),
    ("all_pizzas", "large",
     "Show every pizza on the menu with its type, the number sold in 2015 and the revenue.",
     "pizzaplace",
     'r("pizzaplace").group_by("name", "type").agg(pizzas_sold=pl.len(), '
     'revenue=pl.col("price").sum().round(2)).sort("pizzas_sold", descending=True)'),
    ("sp500_late_2015", "large",
     "Show the S&P 500's daily open, high, low, close and volume for the last 30 trading days "
     "of 2015.",
     "sp500",
     'r("sp500").sort("date").tail(30).select("date", pl.col("open", "high", "low", "close")'
     '.round(2), "volume")'),
    ("metro_top30", "large",
     "List the 30 busiest Paris Métro stations with their lines and passenger numbers.",
     "metro",
     'r("metro").sort("passengers", descending=True, nulls_last=True).head(30)'
     '.select("name", "lines", "passengers")'),
    ("proton_constants", "large",
     "List the physical constants that involve the proton, with their values, uncertainties "
     "and units.",
     "constants",
     'r("constants").filter(pl.col("name").str.contains("proton"))'
     '.select("name", "value", "uncert", "units")'),
    ("all_lab_results", "large",
     "Show all of the patient's lab results on days 3, 5, 7 and 9, with the units and the "
     "normal range for each test.",
     "illness",
     'r("illness").select("test", "units", "day_3", "day_5", "day_7", "day_9", "norm_l", '
     '"norm_u")'),
    ("gibraltar_day", "large",
     "Show me every weather reading at Gibraltar on 15 May 2023.",
     "gibraltar",
     'r("gibraltar").filter(pl.col("date") == "2023-05-15").select("time", "temp", '
     '"dew_point", "humidity", "wind_dir", "wind_speed", "pressure", "condition")'),
    ("solar_zenith_morning", "large",
     "Show the solar zenith angle through the morning at 40°N and 50°N, in January, April, "
     "July and October.",
     "sza",
     'r("sza").filter(pl.col("latitude").is_in([40, 50]), pl.col("month").is_in(["jan", "apr", '
     '"jul", "oct"])).with_columns(true_solar_time=pl.format("{}:{}", '
     'pl.col("tst").cast(pl.String).str.zfill(4).str.slice(0, 2), '
     'pl.col("tst").cast(pl.String).str.zfill(4).str.slice(2, 2)))'
     '.pivot(on="month", index=["latitude", "true_solar_time"], values="sza")'
     '.filter(pl.any_horizontal(pl.col("jan", "apr", "jul", "oct").is_not_null()))'),
    ("cannes_2019", "large",
     "List the films in competition at Cannes in 2019, with the director, the countries and "
     "the running time.",
     "films",
     'r("films").filter(pl.col("year") == 2019).select("title", "director", '
     '"countries_of_origin", "run_time")'),
    ("tallest_people", "large",
     "Who in our contact list is 178 cm or taller? Give their country, height and weight, "
     "tallest first.",
     "peeps",
     'r("peeps").filter(pl.col("height_cm") >= 178)'
     '.sort("height_cm", "name_family", descending=[True, False])'
     '.select(name=pl.format("{} {}", "name_given", "name_family"), country="country", '
     'height_cm="height_cm", weight_kg="weight_kg")'),
    ("light_stable_nuclides", "large",
     "List the stable nuclides of the first ten elements with their natural abundance and "
     "atomic mass.",
     "nuclides",
     'r("nuclides").filter(pl.col("z") <= 10, pl.col("is_stable")).sort("z", "n")'
     '.select(element=pl.col("z").map_elements(lambda z: ELEMENTS[z - 1], pl.String), '
     'isotope=pl.format("{}-{}", "element", pl.col("z") + pl.col("n")), '
     'abundance="abundance", atomic_mass_u=(pl.col("atomic_mass") / 1e6).round(9))'),
    ("fastest_oh", "large",
     "Which 30 compounds react fastest with OH at 298 K? Give the formula, the compound type "
     "and the rate constant.",
     "reactions",
     'r("reactions").drop_nulls("OH_k298").sort("OH_k298", descending=True).head(30)'
     '.select("cmpd_name", "cmpd_formula", "cmpd_type", "OH_k298")'),
    ("all_photolysis", "large",
     "List every photolysis reaction in this data: the compound, its formula and type, the "
     "products and the parameters l, m and n.",
     "photolysis",
     'r("photolysis").select("cmpd_name", "cmpd_formula", "type", "products", "l", "m", "n")'),
    ("canada_population", "large",
     "Show Canada's population each year from 1990 to 2022, with the change from the year "
     "before.",
     "countrypops",
     'r("countrypops").filter(pl.col("country_name") == "Canada", pl.col("year") >= 1989)'
     '.sort("year").with_columns(change=pl.col("population").diff())'
     '.filter(pl.col("year") >= 1990).select("year", "population", "change")'),
]
# fmt: on

STRATA = {
    "small": "small and flat: ≤ 5 rows, ≤ 4 columns, no structure",
    "medium": "medium with structure: groups, spanners or formatted numbers",
    "large": "large: 20–50 rows",
}


def tidy(df: pl.DataFrame) -> pl.DataFrame:
    """Float columns as a person would paste them: whole numbers without ".0" (949, not 949.0),
    and no binary-float tails (1.602176634e-19, not 1.6021766340000001e-19)."""
    out = []
    for name, dtype in df.schema.items():
        col = df[name]
        if dtype.is_float():
            vals = col.drop_nulls()
            if (vals == vals.round(0)).all():
                col = col.cast(pl.Int64)
            else:
                col = col.map_elements(lambda x: f"{x:.15g}", pl.String)
        out.append(col)
    return pl.DataFrame(out)


def main() -> None:
    review = [
        "# Preference requests, for review",
        "",
        "The 48 requests (VENUE_EVALS_PLAN.md §4.1), each as both conditions send it: the "
        "question, then the data as a CSV block. Made by `make.py`, which has the Polars code "
        "for each extract. Model-drafted (Claude Opus 5), 2026-12-24.",
        "",
    ]
    for stratum, desc in STRATA.items():
        review += [f"## {desc}", ""]
        for item_id, s, prompt, source, extract in ITEMS:
            if s != stratum:
                continue
            df = tidy(eval(extract, {"r": r, "pl": pl, "ELEMENTS": ELEMENTS}))
            d = HERE / item_id
            d.mkdir(exist_ok=True)
            spec = {
                "id": item_id,
                "stratum": s,
                "prompt": prompt,
                "source": f"model-drafted 2026-12-24 from data/{source}.csv",
                "extract": extract,
            }
            (d / "prompt.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
            df.write_csv(d / "data.csv")
            item = preference.load(item_id)
            rows, cols = item.shape
            review += [
                f"### {item_id} ({rows} rows, {cols} columns; data/{source}.csv)",
                "",
                "````",
                item.message(),
                "````",
                "",
            ]
    (HERE / "REVIEW.md").write_text("\n".join(review))
    items = preference.load_all()
    problems = preference.problems(items)
    print(f"{len(items)} items, {len(problems)} problems")
    for p in problems:
        print(p)


if __name__ == "__main__":
    main()
