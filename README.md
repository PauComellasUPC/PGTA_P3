# PGTA Project 3 - Flight Data Analysis Pipeline

## Overview

This pipeline analyzes departure flight data from Barcelona El Prat Airport (LEBL), focusing on flights departing from runways **24L** and **06R**. The system performs comprehensive analysis including separation violations, turn detection, noise monitoring, and IAS (Indicated Air Speed) analysis.

## Table of Contents

- [Quick Start](#quick-start)
- [Pipeline Architecture](#pipeline-architecture)
- [Data Formats](#data-formats)
- [Main Functions](#main-functions)
- [Output Files](#output-files)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)

---

## Quick Start

### Prerequisites

It is assumed that the user has Python installed and added to the path.

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

### Running the Pipeline

```bash
python main.py
```

The pipeline will:
1. Process flight data from `Inputs/` directory
2. Generate analysis results in `Outputs/` directory
3. Create interactive maps and visualizations
4. Generate an HTML dashboard at `dashboard.html`



---

## Pipeline Architecture

### Execution Flow

```
main.py
├── Step 1: Generate Flight Starts (generate_starts.py)
├── Step 2: Analyze Violations (analyze_violations.py)
├── Step 3: Analyze Turns (analyze_turns.py)
├── Step 4: Analyze IAS (analyze_ias.py)
├── Step 5: Analyze Noise Monitor (analyze_noise_monitor.py)
├── Step 6: Create Separation Plot (create_separation_plot.py)
├── Step 6.5: Create Turn Altitude Histogram (create_turn_altitude_histogram.py)
├── Step 6.6: Create IAS Histograms (create_ias_histograms.py)
├── Step 7: Generate Interactive Map (create_advanced_interactive_map.py)
├── Step 8: Generate Reports (generate_reports.py)
├── Step 8.5: Generate Filtered Noise Visualizations (create_filtered_plots.py)
├── Step 9: Convert CSV to XLSX (convert_csv_to_xlsx.py)
├── Step 10: Generate Dashboard (generate_html_dashboard)
```

### Core Modules

#### `functions/data_loader.py`
**Purpose**: Centralized data loading and filtering

**Key Features**:
- Loads radar data (CSV) and flight plan data (Excel)
- Filters flights to only studied runways (24L, 06R)
- Handles duplicate callsigns with unique ID assignment
- **Geometric runway matching**: Uses threshold coordinates to correctly assign flights to runways
- Splits radar tracks based on time gaps (>30 minutes)

**Main Function**:
```python
load_and_filter_data(radar_path, plan_path, verbose=True)
# Returns: (df_radar_filtered, df_plan_filtered)
```

**Duplicate Callsign Handling**:
1. Sorts flight plan by date/time
2. Assigns unique IDs (e.g., `ICC03_1`, `ICC03_2`)
3. Splits radar data by time gaps
4. **Geometrically matches** radar tracks to flight plan entries by runway
5. Filters out non-studied runway departures

#### `functions/geo_utils.py`
**Purpose**: Geographic calculations

**Key Functions**:
- `haversine_distance(lat1, lon1, lat2, lon2)`: Calculate distance between coordinates
- `xy_to_latlon(x, y)`: Convert local XY coordinates to Lat/Lon
- `calculate_heading(lat1, lon1, lat2, lon2)`: Calculate bearing between points
- `point_in_square(lat, lon, corners)`: Check if point is within square area

#### `functions/reporting.py`
**Purpose**: Generate visualizations and statistical reports

**Key Functions**:
- `plot_distance_distributions(master)`: Histograms of TWR/TMA distances with violation zones
- `plot_violation_rates(master)`: Bar charts of violation rates by runway
- `plot_twr_vs_tma_scatter(master)`: Scatter plot comparing TWR vs TMA distances
- `generate_summary_statistics(master)`: Calculate aggregate statistics

#### `scripts/create_filtered_plots.py`
**Purpose**: Generate noise monitor visualizations with geographic filtering

**Key Functions**:
- `create_noise_distance_histogram()`: Histogram of minimum distances
- `create_noise_distance_distribution()`: Statistical distribution (KDE)
- `create_noise_compliance_bar()`: Compliance rates by distance category

#### `functions/noise_monitor.py`
**Purpose**: Analyze aircraft proximity to noise monitor

**Key Functions**:
- `analyze_noise_monitor(df_radar, df_plan)`: Find closest approach point for each flight
- Calculates distance and altitude at closest point
- Uses haversine distance for accuracy

---

## Data Formats

### Input Files

#### 1. Radar Data (`Inputs/P3_04h_08h_with_xy.csv`)

**Format**: CSV with the following columns:

| Column | Type | Description |
|--------|------|-------------|
| `TI` | string | Aircraft callsign |
| `Time` | HH:MM:SS | Timestamp of radar point |
| `LAT` | float | Latitude (degrees) |
| `LON` | float | Longitude (degrees) |
| `H(ft)` | int | Altitude (feet) |
| `X` | float | Local X coordinate (meters) |
| `Y` | float | Local Y coordinate (meters) |
| `thr_distance_nm` | float | Distance from threshold (NM) |
| `ATCZone` | string | ATC zone (TWR/TMA) |

**Sampling**: 1-second intervals

#### 2. Flight Plan (`Inputs/P3_DEP_LEBL.xlsx`)

**Format**: Excel with the following columns:

| Column | Type | Description |
|--------|------|-------------|
| `Indicativo` | string | Aircraft callsign |
| `PistaDesp` | string | Departure runway (e.g., LEBL-24L) |
| `Fecha` | date | Departure date |
| `Hora` | time | Scheduled departure time |
| `TipoAeronave` | string | Aircraft type (ICAO code) |
| `Estela` | string | Wake turbulence category (L/M/H/J) |
| `Destino` | string | Destination airport |

### Output Files

#### Analysis Files (CSV + XLSX)

All analysis files are available in both CSV and Excel formats:

1. **`master_events.csv/xlsx`**
   - Complete dataset with all calculated metrics
   - Columns: callsign, runway, distances, violations, turn info, IAS, noise data

2. **`violations_analysis.csv/xlsx`**
   - Detailed violation records
   - Columns: flight pair, distance, violation type, severity

3. **`turns_analysis.csv/xlsx`**
   - Turn detection results
   - Columns: callsign, turn_lat, turn_lon, turn_alt_ft, heading_change, bcn_radial_distance_nm

4. **`ias_analysis.csv/xlsx`**
   - IAS at specific points
   - Columns: callsign, ias_850ft, ias_1500ft, ias_thr, alt_850ft, alt_1500ft

5. **`noise_monitor_analysis.csv/xlsx`**
   - Closest approach to noise monitor
   - Columns: callsign, min_distance_nm, altitude_at_closest_ft, lat_at_closest, lon_at_closest

6. **`summary_statistics.csv/xlsx`**
   - Aggregated statistics by flight

7. **`dashboard/agg_runway_stats.csv/xlsx`**
   - Statistics aggregated by runway

8. **`dashboard/fact_violations.csv/xlsx`**
   - Fact table of all violations

#### Visualization Files

- **`Outputs/plots/*.png`**: Statistical visualizations
  - **Separation**: `separation_evolution.png` (Time vs Distance)
  - **Turns**: `turn_altitude_histogram.png` (Altitude at turn start)
  - **IAS**: `ias_histogram_thr.png`, `ias_histogram_850.png`, `ias_histogram_1500.png`
  - **Threshold**: `alt_histogram_thr.png` (Altitude at threshold)
  - TWR/TMA distance histograms
  - Violation rate bar charts
  - TWR vs TMA scatter plots
  - Noise distance histogram & distribution
  - Noise compliance bar chart

- **`Outputs/interactive_map.html`**: Interactive Folium map
  - Flight trajectories by runway
  - Turn start points
  - Noise monitor location
  - Layer controls for filtering

- **`Outputs/turn_starts.kml`**: Google Earth file with turn points

#### Reports

- **`Outputs/violations_summary.txt`**: Text summary of violations

---

## Main Functions

### Violation Detection

**Location**: `scripts/analyze_violations.py`

**Separation Standards**:
- **TWR (Tower)**: 3 NM minimum
- **TMA (Terminal)**: 3 NM minimum
- **Wake Turbulence**: Variable based on aircraft categories (L/M/H/J)

**Detection Logic**:
1. For each pair of consecutive flights on same runway:
2. Calculate minimum distance in TWR and TMA zones
3. Check against separation standards
4. Flag violations with severity levels

### Turn Detection

**Location**: `scripts/analyze_turns.py`

**Detection Criteria**:
- Heading change > 5 degrees
- Altitude > 850 ft
- Within 10 NM of BCN VOR

**Output**: Turn start point (lat/lon), altitude, heading change

### IAS Analysis

**Location**: `scripts/analyze_ias.py`

**Measurement Points**:
- At threshold crossing (THR)
- At 850 ft altitude
- At 1500 ft altitude

**Method**: Interpolation from radar data (1s sampling)

### Noise Monitor Analysis

**Location**: `scripts/analyze_noise_monitor.py`

**Monitor Location**: 
- Lat: 41.2971°N
- Lon: 2.0785°E

**Analysis**: Finds closest approach point for each flight

---

## Configuration

### Constants (`constants.py`)

```python
# Runway Thresholds
THR_24L_LAT = 41.292194  # 41°17'31.99"N
THR_24L_LON = 2.103280   # 2°06'11.81"E
THR_06R_LAT = 41.282311  # 41°16'56.32"N
THR_06R_LON = 2.074350   # 2°04'27.66"E

# Noise Monitor
MONITOR_LAT = 41.2971
MONITOR_LON = 2.0785

# Separation Standards
TWR_MIN_SEPARATION_NM = 3.0
TMA_MIN_SEPARATION_NM = 3.0

# Wake Turbulence Separation (NM)
WAKE_SEPARATION = {
    ('J', 'J'): 6, ('J', 'H'): 7, ('J', 'M'): 8, ('J', 'L'): 9,
    ('H', 'H'): 4, ('H', 'M'): 5, ('H', 'L'): 6,
    ('M', 'M'): 3, ('M', 'L'): 5,
    ('L', 'L'): 3
}
```

### Allowed Runways

Only flights from these runways are analyzed:
- `LEBL-24L`
- `LEBL-06R`

All other runways (24R, 06L, 25L, 25R, 07L, 07R, etc.) are **automatically filtered out**.

---

## Troubleshooting

### Issue: Seeing flights from non-studied runways in the map

**Solution**: 
1. The map file may be cached. Regenerate by running `python main.py`
2. Hard refresh your browser (Ctrl+F5 or Cmd+Shift+R)
3. Verify filtering is working: `python scripts/check_flights.py`

### Issue: Duplicate callsigns showing incorrect runway

**Solution**: 
- The geometric matching algorithm automatically assigns flights to the correct runway based on their actual departure position
- If issues persist, check that `constants.py` has correct threshold coordinates

### Issue: Missing data in analysis files

**Solution**:
- Check that input files exist in `Inputs/` directory
- Verify file formats match expected schemas
- Check console output for error messages

### Issue: Pipeline fails during execution

**Solution**:
1. Check Python version (3.8+ required)
2. Verify all dependencies are installed
3. Check disk space in `Outputs/` directory
4. Review error messages in console

---

## Dashboard Access

After running the pipeline, open `dashboard.html` in a web browser to access:
- Interactive maps
- Analysis reports (CSV and Excel downloads)
- Statistical visualizations
- Summary statistics

---

## Technical Notes

### Geometric Runway Matching

The pipeline uses a sophisticated geometric matching algorithm for duplicate callsigns:

1. **Time-based splitting**: Radar tracks are split when gaps > 30 minutes occur
2. **Geometric detection**: Each track's first point is compared to runway thresholds
3. **Distance calculation**: Squared Euclidean distance to THR_24L and THR_06R
4. **Runway assignment**: Track matched to closest threshold
5. **Plan matching**: Radar track matched to flight plan entry with same runway
6. **Fallback**: If runways match, use time-based ordering

This ensures correct classification even when flights depart out of scheduled order.

### Data Quality

- **Radar data**: 1-second sampling provides high temporal resolution
- **Interpolation**: Used for IAS analysis at specific altitudes
- **Filtering**: Automatic removal of non-studied runway departures
- **Validation**: Built-in checks for data consistency

---

## Support

For issues or questions:
1. Check this README
2. Review console output for error messages
3. Verify input data formats
4. Check `Outputs/` directory for detailed logs

---

**Generated by**: PGTA Project 3 Analysis Pipeline  
**Last Updated**: 2025-11-30
