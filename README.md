# Data Center Footprint

**Live app:** [Data Center Footprint on Streamlit](https://mikx6wsvgtun4fbg9xwepu.streamlit.app/)

*Bringing transparency to what AI data centers mean for communities.*

## Why we built this

AI is driving a boom in data centers, but clear public information about who they affect and what they cost is hard to find. **Data Center Footprint** is an interactive dashboard that puts that information in one place, so people can separate fact from myth.

We focus on **Virginia**, which has one of the largest concentrations of data centers in the country.

Finding reliable data was one of our biggest challenges. Data on data center locations, income, race, and tract boundaries is scattered across sources, and many states don't report tax exemption costs at all. Rather than hide those gaps, we show them, because missing data is part of the story.

## How it's built

- **Python + Pandas** for cleaning, merging, and summarizing data
- **Streamlit + Plotly** for the interactive maps and charts (Matplotlib for one chart)
- **Shapely / GeoPandas** for placing data centers inside census tract and county boundaries
- **SciPy** for Spearman correlations and p-values

Each teammate built one layer, and we combined them into a single public site. Every layer is a separate page in the app and asks one question about data centers and their communities.
## Team

- **Aquila**: Layer 01, Demographics
- **Abigail**: Layers 02 and 03, Policy and Environment
- **Rob**: Layer 04, Crime Correlation
- **Fatama**: Layer 05, Employment Impact

## The layers

### Layer 01: Demographic Aspect (Aquila)

**Question:** Do Virginia's data centers sit in places with lower household income or a different racial makeup than the state overall?

Two pages work at the **census tract** level, a much finer view than counties or zip codes. Each data center is placed in a tract by its latitude and longitude.

- **Income page:** a map of median household income (or data center counts) by tract, summary cards comparing tracts with and without data centers against the Virginia average, a Spearman correlation, and a chart of how data centers fall across income quartiles.
- **Race page:** a map of any selected racial or ethnic group's share of residents, a comparison table (tracts with data centers vs. without vs. all of Virginia), and an expandable table covering every group.

Users can filter by data center status (operating, proposed, etc.) and toggle individual site markers.

**Methods notes**
- Group averages are weighted by households (income) or population (race).
- We use Spearman (rank-based) correlation because most tracts have zero data centers. We also flag that neighboring tracts aren't independent, so p-values may overstate significance.
- Northern Virginia holds a large share of the sites and is also high-income, so results can be driven by a handful of tracts.

**Sources:** U.S. Census Bureau, 2020 Decennial Census (table P9) for race; American Community Survey 2020 (tables S1901/S1903) for income; Census cartographic tract boundaries; Virginia data center inventory.

### Layer 02: Policy Aspect (Abigail)

**Question:** Is there a correlation between the sales tax revenue a state gives up and the number of data centers it has?

A scatter plot (linear or log scale) of **sales tax exemption cost vs. number of data centers** for the eight states that publicly report their costs: TX, VA, IL, GA, OH, MN, WA, and TN. It shows the correlation (r), R-squared, a trend line, and the data behind the chart. A plain-language section explains what the statistics mean, and a context section covers state incentive policy.

**Caveats:** This is a small sample of only the states that disclose figures. Years and scope differ by state (some include local taxes), so the true national cost is likely higher. The chart shows a link, not causation.

**Sources:** Good Jobs First, *Cloudy With a Loss of Spending Control* (April 2025); datacentermap.com/usa; Center on Budget and Policy Priorities.

### Layer 03: Environmental Aspect (Abigail)

**Question:** How much water does a data center use per day, and how does that compare to Olympic swimming pools and households?

An interactive visual lets users pick 1 to 5 data centers and see their daily water use converted into Olympic-sized pools and families of four, with a log-scale bar chart. Background sections explain how cooling methods (evaporative, air, liquid) drive water use, and why public water data is so hard to find. Public records requests to 31 Virginia data center localities found 25 had signed NDAs with data centers (over 80%).

**Assumptions:** about 47.67 million gallons per day per data center (a national estimate, not Virginia-specific), 660,000 gallons per Olympic pool, and 400 gallons per day for a family of four.

**Sources:** Lawrence Berkeley National Laboratory, *2024 United States Data Center Energy Usage Report*; EPA WaterSense.

### Layer 04: Crime Correlation Aspect (Rob)

**Question:** Is there a correlation between where data centers are built and crime in surrounding residential areas?

A county and independent-city analysis that joins Virginia safety scores with data center project counts. It includes a scatter plot (optional log axis), Pearson and Spearman correlations, a choropleth safety map with project locations overlaid, a sortable data table, and a CSV download. Project coordinates are checked against Census county boundaries to correct ambiguous county labels.

**Caveats:** Safety scores are composite measures, not violent crime or homicide rates. County-level comparisons don't capture neighborhood effects, don't control for population, area, or income, and don't establish causation.

**Sources:** CrimeByCounty Virginia safety scores; Virginia data center inventory; U.S. Census Bureau 2024 cartographic boundaries.

### Layer 05: Employment Impact Aspect (Fatama)

**Question:** Do counties with data centers experience greater employment growth?

**Deeper scale:** Is Loudoun County's impressive economic growth a result of data center expansion, or are data centers benefiting from an already thriving economy? And to what extent does that growth benefit surrounding communities?

## Running locally

```bash
pip install -r requirements.txt
streamlit run app.py  
```

Project layout:

```
├── pages/               # one file per layer
├── raw_data/            # data center inventory, Census CSVs, safety scores
├── images/              # icons used in the water comparison
├── tract_utils.py       # shared helpers for the census-tract pages
└── requirements.txt
```

**Dependencies:** `streamlit`, `pandas`, `numpy`, `plotly`, `matplotlib`, `shapely`, `geopandas`, `requests`, `scipy` 

> Streamlit Community Cloud installs only what is listed in `requirements.txt`, so every package above must be in that file. A missing `scipy` makes p-values silently disappear on the deployed app.

## Data limitations

- Data center inventories are incomplete and status labels change over time.
- Tax exemption data exists only for states that choose to disclose it.
- Per-facility water use is rarely reported, so our water figures are national estimates.
- Correlation is not causation. Every page shows association, not why data centers were sited where they were.
