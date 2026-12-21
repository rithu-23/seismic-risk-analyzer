# Global Earthquake Catalog & Seismic Risk Analyzer

AAI/CPE/EE 551 – Course Project

## 1. Project description

### Overview
Earthquakes cannot be predicted, but their statistics are very stable. This program turns two years of
real, public USGS earthquake data (every M4.5+ earthquake worldwide in 2023–2024, about 14,000 events)
into clear risk information. It answers questions such as:

* Where and how deep do strong earthquakes happen?
* How often should we expect an M6, M6.5 or M7 earthquake, worldwide and in a given region?
* What is the probability of at least one M7+ earthquake in a region in the next 10 years?
* Which regions are producing earthquake swarms or aftershock sequences right now?

**Intended users:** civil and structural engineering students, emergency planners, insurance and risk
analysts, and science educators who need a transparent, reproducible risk estimate. They don't need
specialised seismology software.

### Functionality
1. **Data loading and validation.** The program streams the USGS CSV files and checks every record
   (latitude, longitude, depth, magnitude, time). It skips events that are not earthquakes (such as quarry
   blasts) and reports rows it rejects.
2. **Catalog operations.** You can merge catalogs (`2023 + 2024`), remove duplicate events, filter, select a
   time window (using binary search), list the strongest events, count events per region, and convert to a
   pandas DataFrame.
3. **Global overview.** An epicentre map (size = magnitude, colour = depth), monthly counts, a depth-class
   breakdown, and a comparison of which regions were active in each year.
4. **Gutenberg–Richter analysis.** Estimates the magnitude of completeness (Mc) and fits the a- and
   b-values (Aki–Utsu maximum likelihood with the Shi & Bolt uncertainty). It then derives annual rates
   and recurrence intervals, and checks the model against the counts actually observed.
5. **Regional risk ranking.** Twelve major seismic zones are compared using their b-value, event density,
   M7+ rate, recurrence interval, the Poisson probability of at least one M7+ in 10 years, and a risk level.
6. **Swarm monitor.** Replays the catalog as a live feed through a 48-hour sliding queue. It raises one
   alert per cluster of at least 5 earthquakes within 100 km of each other.
7. **Your own location.** Edit one cell with a latitude/longitude box, a target magnitude and a time horizon
   to get the probability and risk level for any place.
8. **Output.** Charts (PNG) and result tables (CSV) are written to `output/`.

### Data source
* **USGS Earthquake Hazards Program – FDSN Event Web Service**, https://earthquake.usgs.gov/fdsnws/event/1/
* Files used (already included in `data/`, so you don't need to download anything):
  * `data/usgs_m45_2023.csv`: query `format=csv&starttime=2023-01-01&endtime=2024-01-01&minmagnitude=4.5&orderby=time-asc`
  * `data/usgs_m45_2024.csv`: query `format=csv&starttime=2024-01-01&endtime=2025-01-01&minmagnitude=4.5&orderby=time-asc`
* USGS data is in the U.S. public domain, so there are no IP issues. **All analysis uses this real
  data.** The only synthetic numbers are random magnitudes that the unit tests generate
  with NumPy to check the b-value estimator against a known answer.

## 2. Project file / module structure

```
seismic-risk-analyzer/
├── main.ipynb              # MAIN PROGRAM (Jupyter Notebook) - imports the modules below
├── seismic/                # Package of supporting modules (written in VS Code)
│   ├── __init__.py         # Package header / module list
│   ├── earthquake.py       # Earthquake class + InvalidEarthquakeError
│   ├── catalog.py          # EarthquakeCatalog (composition) + RegionalCatalog (inheritance)
│   ├── data_loader.py      # CSV generator reader, load_catalog(), save_dataframe(), DataLoadError
│   ├── analysis.py         # Gutenberg-Richter fit, rates, probabilities, regional risk table
│   ├── regions.py          # 12 named seismic zones (lat/lon boxes)
│   ├── monitor.py          # SwarmMonitor (queue / deque) + haversine distance
│   ├── utils.py            # @timed decorator, closure filters, recursive binary search
│   └── visualization.py    # matplotlib charts
├── tests/
│   └── test_seismic.py     # 16 pytest test cases
├── data/                   # USGS input data (CSV)
│   ├── usgs_m45_2023.csv
│   └── usgs_m45_2024.csv
├── output/                 # Created when the notebook runs (charts + CSV results)
├── requirements.txt        # Python dependencies
├── pytest.ini              # pytest configuration (test folder + import path)
└── README.md
```

## 3. Dependencies, environment and kernel

| Item | Version used / required |
|------|-------------------------|
| Python | **3.12, 3.13 or 3.14** (developed and tested on 3.14.5) |
| numpy | ≥ 2.0 (tested 2.5.5): arrays, statistics, b-value maths |
| pandas | ≥ 2.2 (tested 3.1.2): DataFrames, resampling, result tables |
| matplotlib | ≥ 3.9 (tested 3.11.2): all charts |
| pytest | ≥ 8.0: unit tests |
| jupyter, ipykernel | runs `main.ipynb` |

Standard-library modules used: `csv`, `pathlib`, `datetime`, `math`, `collections` (`deque`, `Counter`),
`functools`, `time`, `typing`.

**Jupyter kernel:** `Python 3 (ipykernel)`. This is the default kernel of the virtual environment created
below, using Python 3.12–3.14. If you use VS Code, choose the interpreter `.venv` (Python 3.12+) as the kernel.

## 4. Step-by-step instructions to install and run

The grader can follow these steps exactly. Commands are given for **macOS (Terminal)** and
**Windows (PowerShell)**.

### Step 1: Install Python 3.12, 3.13 or 3.14
* **macOS:** download the installer from https://www.python.org/downloads/macos/, or run `brew install python@3.13`.
* **Windows:** download the installer from https://www.python.org/downloads/windows/.
  On the first installer screen, **tick "Add python.exe to PATH"**, then click *Install Now*.

Check the version (it must print 3.12.x, 3.13.x or 3.14.x):
```bash
# macOS
python3 --version
# Windows
py --version
```

### Step 2: Download the project
Either download the ZIP (green **Code** button → **Download ZIP**, then unzip it), or clone the repository:
```bash
git clone https://github.com/rithu-23/seismic-risk-analyzer.git
```

### Step 3: Open a terminal in the project folder
```bash
cd seismic-risk-analyzer   # the folder that contains main.ipynb and README.md
```
(If you downloaded the ZIP, the folder is called `seismic-risk-analyzer-main`, so run `cd seismic-risk-analyzer-main`.)

### Step 4: Create and activate a virtual environment
```bash
# macOS
python3 -m venv .venv
source .venv/bin/activate
```
```powershell
# Windows (PowerShell)
py -m venv .venv
.venv\Scripts\Activate.ps1
```
Your prompt should now start with `(.venv)`. On Windows, if PowerShell says that running scripts is
disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer `Y`, and activate again.

### Step 5: Install the dependencies
```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Step 6: Run the tests (optional but recommended)
```bash
python -m pytest -v
```
Expected result: **`16 passed`**.

### Step 7: Run the main program (`main.ipynb`)
**Option A: Jupyter in the browser**
```bash
jupyter notebook main.ipynb
```
1. A browser tab opens with the notebook.
2. Check that the kernel name in the top-right corner is **Python 3 (ipykernel)**.
3. In the menu, click **Run → Run All Cells** (in the classic interface: **Kernel → Restart & Run All**).
4. Wait about 10–20 seconds. The last cell prints
   `main.ipynb finished successfully - analysed 14040 earthquakes.`

**Option B: VS Code**
1. Open the project folder in VS Code (**File → Open Folder…**) and install the *Python* and *Jupyter*
   extensions if VS Code asks for them.
2. Open `main.ipynb`, click **Select Kernel** (top right) → **Python Environments** → `.venv`.
3. Click **Run All**.

**Option C: command line only (no browser)**
```bash
jupyter nbconvert --to notebook --execute main.ipynb --output main_executed.ipynb
```

### Step 8: Look at the results
* The notebook shows all tables and charts inline.
* The folder `output/` contains `epicenter_map.png`, `monthly_counts.png`, `gutenberg_richter.png`,
  `risk_ranking.png`, `regional_risk.csv`, `swarm_alerts.csv` and `gr_model_check.csv`.

### Step 9: Analyse your own location
In section **7 "Analyse your own location"** of the notebook, edit `MY_REGION_NAME`, `MY_BOUNDS`
`(lat_min, lat_max, lon_min, lon_max)`, `MY_TARGET_MAGNITUDE` and `MY_HORIZON_YEARS`, then re-run that cell
and the one below it. Example for California: `MY_BOUNDS = (32.0, 42.0, -125.0, -114.0)`.
If the box contains too few earthquakes, the program prints an explanation instead of crashing.

### Optional: run a single module on its own
Each module has an `if __name__ == "__main__":` demo, for example:
```bash
python -m seismic.earthquake
python -m seismic.data_loader
python -m seismic.analysis
```

## 5. How the requirements are met

### Part 1 (all 10 components)

| # | Requirement | Where / how |
|---|-------------|-------------|
| 1 | Two meaningful classes with a relationship | `Earthquake` (`seismic/earthquake.py`) and `EarthquakeCatalog` (`seismic/catalog.py`). **Composition:** an `EarthquakeCatalog` holds a list of `Earthquake` objects. **Inheritance:** `RegionalCatalog(EarthquakeCatalog)` adds a bounding box, area, `event_density()` and `centroid()`. `SwarmMonitor` is a fourth class. All have constructors, attributes, methods and are instantiated in `main.ipynb`. |
| 2 | Two meaningful functions | `load_catalog()` (data_loader), `fit_gutenberg_richter()`, `exceedance_probability()`, `regional_risk_table()` (analysis), `haversine_km()` (monitor), `build_regional_catalogs()` (regions), and others. |
| 3 | Two advanced libraries | **NumPy**: magnitude arrays, `np.unique`, cumulative sums, the maximum-likelihood b-value, weighted centroids, spherical area. **pandas**: DataFrames, `resample` for monthly counts, the risk table, CSV export. **matplotlib**: the map, the G-R plot, monthly bars and the risk ranking. |
| 4 | Two exception scenarios and two pytest tests | `DataLoadError` for missing files, unreadable files or missing columns (`read_rows`). `InvalidEarthquakeError` for non-numeric, NaN or out-of-range values (`Earthquake._check_range`). `TypeError` when adding a non-Earthquake to a catalog. `ValueError` when there is too little data to fit, or for bad probabilities or boxes. The notebook demonstrates them in section 2a and section 7. **16 pytest tests** in `tests/test_seismic.py`. |
| 5 | Data I/O | Reads the USGS CSV files with `csv.DictReader` (`read_rows`). Writes CSV results (`save_dataframe`) and PNG charts (`save_figure`) to `output/`. |
| 6 | Two loops and two if statements | Loops: `for row in reader` (`read_rows`), `for row in read_rows(...)` (`load_catalog`), `while self.recent and ...` (`SwarmMonitor.process`), `for region in regional_catalogs` (`regional_risk_table`). Ifs: type and region checks in `load_catalog`, `depth_class`, `risk_level`, `SwarmMonitor.process`. |
| 7 | Two mutable and two immutable types | Mutable: `list` (`catalog.events`, `alerts`), `dict` (load report, `SEISMIC_ZONES`, `region_counts`), `set` (`_ids`, `regions()`), `deque`. Immutable: `tuple` (`LATITUDE_RANGE`, `DEPTH_CLASSES`, bounds, `GutenbergRichterFit`), `str` (event id, place, region), numbers (`float` magnitude and depth, `int` counts), `frozenset` (`NUMERIC_FIELDS`). |
| 8 | `__str__` and another operator overload | `__str__` in `Earthquake`, `EarthquakeCatalog`, `RegionalCatalog` and `SwarmMonitor`. Also `__add__` (merge catalogs), `__len__`, `__iter__`, `__getitem__`, `__contains__`, `__eq__`, `__hash__`, `__lt__` (sort by magnitude) and `__repr__`. |
| 9 | Docstrings, headers, comments | Every module starts with a header docstring (purpose, course, author). Every class and function has a docstring directly below its definition. Comments explain the science and the design decisions. |
| 10 | `__name__` | Every module in `seismic/` ends with `if __name__ == "__main__":` and a self-demo. The last cell of `main.ipynb` also uses `if __name__ == "__main__":`. |

### Part 2 (I implemented 10; at least 4 are required)

| Component | Where |
|-----------|-------|
| **Comprehensions** | list comprehensions in `catalog.values()`, `to_dataframe()` and `SwarmMonitor.process`; set comprehensions in `regions()`; dict comprehensions in the notebook's timing report |
| **Built-in library/module** | `csv`, `pathlib`, `datetime`, `math`, `collections` (`Counter`, `deque`), `functools`, `time` |
| **Generator** | `read_rows()` streams CSV rows with `yield`. `SwarmMonitor.run()` yields alerts. `RegionalCatalog.__init__` uses a generator expression |
| **Special functions** | `filter()` in `EarthquakeCatalog.filter`, `lambda` sort key in `_sort` |
| **Set operations** | `missing = set(REQUIRED_COLUMNS) - header`. Intersection, difference and union in `SwarmMonitor.process`. Regions active in both years in the notebook (`&`, `-`) |
| **Recursion** | `utils.binary_search_first()`, used by `EarthquakeCatalog.between()` |
| **Closure** | `utils.make_magnitude_filter()` and `utils.make_box_filter()` return predicates that remember their bounds |
| **Decorator** | `utils.timed` decorates `load_catalog`, `fit_gutenberg_richter` and `regional_risk_table` |
| **`getattr()`** | `EarthquakeCatalog.values(field)` and `__contains__` |
| **Linear data structure** | FIFO **queue** (`collections.deque`) in `SwarmMonitor`, plus the time-sorted list/array used for binary search |

### Grading rubric checklist
* **Correctness:** the notebook runs from top to bottom without errors, and 16 tests pass. The b-value
  estimator is checked against synthetic data with a known b = 1.0. The G-R model is compared against
  observed counts in the notebook (section 4a). Edge cases covered: invalid records, missing files, wrong
  columns, regions with too few events, reversed filter bounds, and probabilities outside [0, 1].
* **Code structure:** `main.ipynb` is the main program, and all classes and functions are in `seismic/*.py`.
* **Style:** PEP 8 names (`snake_case` functions, `PascalCase` classes, `UPPER_CASE` constants),
  descriptive variable names, docstrings and comments throughout.
* **Documentation:** this README covers the data source, dependencies, kernel, run steps, requirement
  mapping and contributions.

## 6. Results (from the included data)
* 14,040 earthquakes loaded. 8 non-earthquake events were skipped and 0 records rejected.
* Global fit: Mc = 4.7, **b = 1.14 ± 0.01**, which predicts about 123 M6+ earthquakes per year
  (123 were observed).
* The highest 10-year M7+ probabilities are in Papua New Guinea, Tonga, Indonesia and the Philippines
  (over 99 %). The lowest of the 12 zones are California and Italy-Greece (about 20 %).
* The swarm monitor raised 145 alerts in two years. The largest include the 2023 Türkiye M7.8 sequence
  and the 2024 Noto (Japan) M7.5 sequence.

**Limitations:** the risk estimates use only two years of M4.5+ data and simple rectangular zones. They
are educational estimates, not official hazard assessments.

## 7. Group members and contributions

| Name | Email | Stevens ID |
|------|-------|------------|
| Rethick Arun | rarun@stevens.edu | 20035348 |

This is an individual project, so Rethick Arun completed all of it: problem selection, data collection, class
design, analysis modules, the notebook, tests, documentation and the video.

## 8. Project Video

**YouTube (Unlisted):** https://www.youtube.com/watch?v=KoyTZ5T3D30
