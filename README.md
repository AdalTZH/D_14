# CoheRent

CoheRent is a Datathon project about Singapore’s HDB whole-flat rental market through Q3 2026. It identifies where rents rose fastest, examines how rents relate to factors such as employment and commute times, and helps young renters compare towns by rent and travel time.

Central 4-room flats had the largest one-year increase among town and flat-type pairs with published medians at both endpoints. Median rent rose **11.6%**, from S$4,300 to S$4,800 per month between Q3 2025 and Q3 2026. See the [analysis notebook](Datathon.ipynb) and [presentation](PPT.pptx) for the full results.

## Run CoheRent locally

From the repository root, create a virtual environment with Python 3.10.

```sh
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS or Linux. Then install the project dependencies and start Streamlit.

```sh
python -m pip install -r requirements.txt
python -m streamlit run value_finder.py
```

Open [http://localhost:8501](http://localhost:8501). The app uses the cleaned data bundled in the repository, so you can start it without running the notebooks.

## How the ranking works

Choose a workplace, tertiary campus, or town you visit. Set the flat type, number of people splitting rent, travel days per month, and how much an hour of travel time is worth to you. The app shows the top-ranked town, a map, and a breakdown of rent and time costs.

**Monthly score per person = median whole-flat rent ÷ number of renters + monthly round-trip travel hours × value of an hour.** A lower score ranks higher. Set the hourly value to S$0 to rank by rent, with travel time breaking ties.

For a 3-room flat split between two people, with 20 travel days per month and time valued at S$24 per hour, **Geylang** ranks first for Raffles Place and **Bedok** ranks first for Changi Business Park. Rents are published Q3 2026 medians, and travel times are timetable-based estimates from a reference station in each town. The score excludes fares and travel from a specific flat to that station.

## Reproduce the analysis

From the repository root with your virtual environment active and the project dependencies installed, start JupyterLab.

```sh
python -m jupyterlab
```

1. Select your virtual environment’s Python kernel and run all cells in [DataCleaning.ipynb](DataCleaning.ipynb). It reads the source files and precomputed weekday commute estimates from [`data/`](data/) and writes the analysis tables to [`data/cleaned/`](data/cleaned/).
2. Run all cells in [Datathon.ipynb](Datathon.ipynb) to reproduce the rent growth comparisons, factors associated with rents, and renter scenarios.

Run `python rental_activity_by_flat_type.py` to print approval counts by flat type and approvals per 1,000 sold flats.

## Data sources

The project uses HDB rent, approval, and resale records, MOM employment and income data, URA rental and planning-area data, OneMap-geocoded HDB block locations, and a July 2026 public transport timetable based on LTA DataMall inputs. Dataset links are in the [analysis notebook](Datathon.ipynb), and corrections to the published rent data are documented in the [source notes](data/Slide%203%20source%20notes.md).
