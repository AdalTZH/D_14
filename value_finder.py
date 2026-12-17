import json
from pathlib import Path

import pandas as pd


DATA = Path(__file__).resolve().parent / "data" / "cleaned"
DEFAULT_HOURLY_VALUE = 24

CAMPUS_STOPS = {
    "NUS — Kent Ridge": "16171",
    "NTU — Yunnan": "27211",
    "Duke-NUS — Outram": "10018",
    "ITE College Central": "54481",
    "ITE College East": "96119",
    "ITE College West": "44129",
    "LASALLE — McNally": "DT21",
    "LASALLE — Winstedt": "40021",
    "NAFA / UAS — Bencoolen": "07518",
    "National Institute of Education": "27051",
    "Nanyang Polytechnic": "55329",
    "Ngee Ann Polytechnic": "12101",
    "NUS — Bukit Timah": "41011",
    "Republic Polytechnic": "46269",
    "Singapore Management University": "CC2",
    "Singapore Polytechnic": "19091",
    "SIT — Punggol": "NE18",
    "SUSS — Clementi": "12091",
    "SUTD — Upper Changi": "96049",
    "Temasek Polytechnic": "75239",
}

WORK_STOPS = {
    "CBD — Raffles Place": "EW14",
    "Changi Airport": "CG2",
    "Changi Business Park": "97009",
    "Jurong East": "EW24",
    "Mapletree Business City": "15159",
    "Novena": "NS20",
    "one-north / Galaxis": "18159",
    "Outram medical campus": "10018",
    "Paya Lebar": "EW8",
    "Punggol Digital District": "NE18",
    "Tampines Regional Centre": "EW2",
    "Tuas Crescent": "EW31",
}


def rank_towns(rents, trips, stop_id, flat_type, renters, travel_days, hourly_value, extra_walk=0):
    # Find one rent and one travel time per town for the choices made.
    rent_rows = rents[rents["flat_type"] == flat_type]
    trip_rows = trips[trips["stop_id"] == stop_id]
    result = rent_rows.merge(trip_rows, on="town")

    result["Rent per person (S$/mo)"] = result["median_rent"] / renters
    result["One-way trip (min)"] = result["one_way_minutes"] + extra_walk
    result["Travel hours per month"] = result["One-way trip (min)"] * 2 * travel_days / 60
    result["Monthly score (S$)"] = (
        result["Rent per person (S$/mo)"] + result["Travel hours per month"] * hourly_value
    )

    result["town"] = result["town"].str.title()
    result = result.rename(columns={"town": "Town", "origin_station": "From station"})
    columns = ["Town", "From station", "Rent per person (S$/mo)", "One-way trip (min)", "Monthly score (S$)"]
    return result.sort_values(["Monthly score (S$)", "One-way trip (min)"])[columns].reset_index(drop=True)


def main():
    import altair as alt
    import streamlit as st

    st.set_page_config(page_title="HDB Rental Value Finder", layout="wide")
    st.title("Find an HDB rental for your commute")
    rents = pd.read_csv(DATA / "latest_rents.csv")
    trips = pd.read_csv(DATA / "commute_times.csv", dtype={"stop_id": str})
    stops = trips.drop_duplicates("stop_id").sort_values("stop_name").copy()
    stops["label"] = stops["stop_name"] + " [" + stops["stop_id"] + "]"

    # Destination and number inputs follow the Streamlit workshop.
    with st.sidebar:
        st.header("RentBabe")
        purpose = st.radio("Purpose", ["Tertiary study", "Work", "Family"])
        if purpose == "Tertiary study":
            options = {**CAMPUS_STOPS, "Other tertiary campus (pin)": ""}
            selection = st.selectbox("Campus", list(options))
        elif purpose == "Family":
            reference_stops = trips.loc[trips["one_way_minutes"].eq(0)].drop_duplicates("town")
            reference_stops = reference_stops.set_index(reference_stops["town"].str.title()).sort_index()
            options = reference_stops["stop_id"].to_dict()
            selection = st.selectbox("Town to visit", list(options))
            station = reference_stops.loc[selection, "origin_station"]
            st.caption(f"Trips end at {station}, the town reference station.")
        else:
            stop_options = dict(zip(stops["label"], stops["stop_id"]))
            options = {**WORK_STOPS, "Custom workplace (pin)": "", **stop_options}
            selection = st.selectbox("Workplace or transit stop", list(options))

        stop_id = options[selection]
        extra_walk = 0
        if stop_id == "":
            latitude = st.number_input("Latitude", 1.20, 1.47, 1.2841, format="%.5f")
            longitude = st.number_input("Longitude", 103.60, 104.06, 103.8515, format="%.5f")
            # The two coordinates have nearly the same scale in Singapore.
            distance = ((stops["latitude"] - latitude) ** 2 + (stops["longitude"] - longitude) ** 2) ** 0.5
            nearest = stops.loc[distance.idxmin()]
            stop_id = nearest["stop_id"]
            extra_walk = distance.min() * 111 * 1.25 / 4.8 * 60
            st.write(f"Using {nearest['label']} plus about {extra_walk:.0f} min of walking.")
        flat_type = st.selectbox("Flat type", ["3-ROOM", "2-ROOM", "4-ROOM", "5-ROOM", "EXECUTIVE"])
        renters = st.number_input("People splitting the rent", min_value=1, value=2)
        travel_days = st.number_input("Travel days per month", 0, 31, 20)
        hourly_value = st.number_input(
            "Value of time saved (S$/hour)", 0, 200, DEFAULT_HOURLY_VALUE,
            help="The default uses S$3,792 per month over 160 working hours, rounded up from S$23.70. Use 0 for rent alone.",
        )

    ranking = rank_towns(rents, trips, stop_id, flat_type, renters, travel_days, hourly_value, extra_walk)
    best = ranking.iloc[0]
    st.subheader(f"Best Value · {best['Town']}")
    rent_col, trip_col = st.columns(2)
    rent_col.metric("Monthly rent per person", f"S${best['Rent per person (S$/mo)']:,.0f}")
    trip_col.metric("Estimated one-way trip", f"{best['One-way trip (min)']:.0f} min")

    # Match the current ranking to Singapore's indicative URA planning areas.
    areas = json.loads((DATA.parent / "URAPlanningAreas2025.geojson").read_text(encoding="utf-8"))
    balestier = json.loads((DATA.parent / "URABalestierSubzone2019.geojson").read_text(encoding="utf-8"))
    areas["features"].append(balestier)

    approvals = pd.read_csv(DATA / "rental_approvals.csv", usecols=["town", "quarter", "flat_type", "monthly_rent"])
    recent_approvals = approvals[approvals["quarter"] == "2026Q3"]
    tengah = recent_approvals[recent_approvals["town"] == "TENGAH"]
    tengah_rents = tengah["flat_type"].str.title() + " " + tengah["monthly_rent"].map("S${:,.0f}".format)
    selected_approvals = recent_approvals[recent_approvals["flat_type"] == flat_type]
    rents_by_town = selected_approvals.groupby("town")["monthly_rent"]
    rent_ranges = rents_by_town.quantile([0.25, 0.75]).unstack()
    approval_counts = rents_by_town.size()

    towns = ranking.set_index(ranking["Town"].str.upper()).copy()
    towns["Rank"] = ranking.index + 1
    towns["Relative value"] = best["Monthly score (S$)"] / towns["Monthly score (S$)"]
    best_details = {}
    for feature in areas["features"]:
        area = feature["properties"]
        name = area["PLN_AREA_N"]
        is_balestier = area.get("SUBZONE_N") == "BALESTIER"
        town = "CENTRAL" if area["CA_IND"] == "Y" else name
        if name == "KALLANG" or is_balestier:
            town = "KALLANG/WHAMPOA"
        town_rents = rents[rents["town"] == town]
        other_rents = town_rents[town_rents["flat_type"] != flat_type]
        other_prices = other_rents["flat_type"].str.title() + " " + other_rents["median_rent"].map("S${:,.0f}".format)
        area["town"] = town.title()
        area["relative_value"] = 0
        details = {"Planning area": "Balestier (Novena)" if is_balestier else name.title()}
        if town in towns.index:
            result = towns.loc[town]
            rent_share = result["Rent per person (S$/mo)"]
            area["relative_value"] = float(result["Relative value"])
            details.update({
                "Rental town": result["Town"],
                "Relative value": f"{result['Relative value']:.1%}",
                "Rank": int(result["Rank"]),
                "Monthly score per person": f"S${result['Monthly score (S$)']:,.0f}",
                "Whole-flat median per month": f"S${rent_share * renters:,.0f}",
                "Per person per month": f"S${rent_share:,.0f}",
                "One-way commute": f"{result['One-way trip (min)']:.1f} min",
            })
            if town in rent_ranges.index:
                low, high = rent_ranges.loc[town, [0.25, 0.75]]
                details["Middle 50% of whole-flat rents per month"] = f"S${low:,.0f}–S${high:,.0f}"
                details["Q3 2026 rental approvals"] = int(approval_counts[town])
        if not other_prices.empty:
            details["Other whole-flat rents per month"] = " · ".join(other_prices)
        if name == "TENGAH" and not tengah_rents.empty:
            details["Recorded Q3 approvals (per month)"] = " · ".join(tengah_rents)
        area["details"] = details
        if town == best["Town"].upper():
            best_details = details.copy()
            best_details.pop("Planning area")

    st.caption("Hover over a town to see its rents")
    map_data = alt.InlineData(values=areas, format=alt.DataFormat(type="json", property="features"))
    # Leave room on the legend when every ranked town ties.
    lowest_value = min(0.99, float(towns["Relative value"].min()))
    value_scale = alt.Scale(scheme="reds", domain=[lowest_value, 1])
    town_tooltip = alt.ExprRef(expr="datum.properties.details")
    town_shapes = alt.Chart().mark_geoshape(
        stroke="white", strokeWidth=0.7, tooltip=town_tooltip,
    ).encode(
        color=alt.condition(
            "datum.properties.relative_value > 0",
            alt.Color(
                "properties.relative_value:Q", scale=value_scale, title="Relative value",
                legend=alt.Legend(orient="right", format=".0%", gradientLength=150, gradientThickness=10, offset=6),
            ),
            alt.value("#e5eaee"),
        ),
    )

    # Draw the winner's boundary twice for a raised edge over the surrounding towns.
    winner_shape = alt.Chart().transform_filter(f"datum.properties.town === {json.dumps(best['Town'])}")
    shadow = winner_shape.mark_geoshape(
        filled=False, stroke="#291217", strokeWidth=9, strokeJoin="round", tooltip=town_tooltip,
    )
    rim = winner_shape.mark_geoshape(
        filled=False, stroke="#ffcd6a", strokeWidth=3.6, strokeJoin="round", tooltip=town_tooltip,
    )

    # Anchor the Best Value label at the top town's reference station.
    is_best_origin = (trips["town"] == best["Town"].upper()) & (trips["one_way_minutes"] == 0)
    best_station = trips.loc[is_best_origin, ["longitude", "latitude"]].head(1).copy()
    best_station["Label"] = "Best Value"
    label = alt.Chart(best_station).encode(longitude="longitude:Q", latitude="latitude:Q", text="Label:N")
    label_tooltip = alt.ExprRef(expr=json.dumps(best_details))
    outline = label.mark_text(
        dy=-17, fontSize=15, fontWeight="bold", stroke="#291217", strokeWidth=4, tooltip=label_tooltip,
    )
    text = label.mark_text(dy=-17, fontSize=15, fontWeight="bold", color="#ffde8d", tooltip=label_tooltip)
    map_chart = alt.layer(town_shapes, shadow, rim, outline, text, data=map_data).project(
        type="identity", reflectY=True,
    ).properties(
        height=320,
    ).configure_view(stroke=None)
    st.altair_chart(map_chart, width="stretch")

    # Show how the two parts of the score add up for the five best options.
    top_towns = ranking.head(5).copy()
    top_towns["Rent"] = top_towns["Rent per person (S$/mo)"]
    top_towns["Commute time value"] = top_towns["Monthly score (S$)"] - top_towns["Rent"]
    components = ["Rent", "Commute time value"]
    bar_data = top_towns.melt("Town", components, var_name="Component", value_name="Monthly cost")
    bars = alt.Chart(bar_data).mark_bar().encode(
        y=alt.Y("Town:N", sort=top_towns["Town"].tolist(), title=None),
        x=alt.X("Monthly cost:Q", stack="zero", title="Monthly score per person (S$)"),
        color=alt.Color(
            "Component:N", scale=alt.Scale(domain=components, range=["#315DE7", "#F59E0B"]),
            legend=alt.Legend(orient="bottom", title=None),
        ),
        order=alt.Order("Component:N", sort="descending"),
        tooltip=["Town:N", "Component:N", alt.Tooltip("Monthly cost:Q", title="S$ per month", format=",.0f")],
    ).properties(height=alt.Step(28)).configure_view(stroke=None)
    st.altair_chart(bars, width="stretch")

    st.subheader("Ranked towns")
    st.dataframe(ranking.round(1).head(10), hide_index=True)


if __name__ == "__main__":
    main()
