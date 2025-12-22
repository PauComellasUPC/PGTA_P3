# PGTA Projecte 3 - Pipeline d'Anàlisi de Dades de Vol

## Resum

Aquest pipeline analitza dades de vols de sortida de l'Aeroport de Barcelona El Prat (LEBL), centrant-se en els vols que surten de les pistes **24L** i **06R**. El sistema realitza una anàlisi exhaustiva incloent violacions de separació, detecció de viratges, monitorització de soroll i anàlisi d'IAS (Velocitat Indicada).

## Taula de Continguts

- [Inici Ràpid](#inici-ràpid)
- [Arquitectura del Pipeline](#arquitectura-del-pipeline)
- [Formats de Dades](#formats-de-dades)
- [Funcions Principals](#funcions-principals)
- [Fitxers de Sortida](#fitxers-de-sortida)
- [Configuració](#configuració)
- [Resolució de Problemes](#resolució-de-problemes)

---

# Inici Ràpid
## Prerequisits
Se suposa que l'usuari disposa del Python i el té agregat al path.

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

### Executar el Pipeline

```bash
python main.py
```

El pipeline:
1. Processarà les dades de vol del directori `Inputs/`
2. Generarà resultats d'anàlisi al directori `Outputs/`
3. Crearà mapes interactius i visualitzacions
4. Generarà un tauler HTML a `dashboard.html`

---

## Arquitectura del Pipeline

### Flux d'Execució

```
main.py
├── Pas 1: Generar Inicis de Vol (generate_starts.py)
├── Pas 2: Analitzar Violacions (analyze_violations.py)
├── Pas 3: Analitzar Viratges (analyze_turns.py)
├── Pas 4: Analitzar IAS (analyze_ias.py)
├── Pas 5: Analitzar Monitor de Soroll (analyze_noise_monitor.py)
├── Pas 6: Generar Gràfic de Separació (create_separation_plot.py)
├── Pas 6.5: Generar Histograma Alçada Viratge (create_turn_altitude_histogram.py)
├── Pas 6.6: Generar Histogrames IAS (create_ias_histograms.py)
├── Pas 7: Generar Mapa Interactiu (create_advanced_interactive_map.py)
├── Pas 8: Generar Informes (generate_reports.py)
├── Pas 8.5: Generar Visualitzacions de Soroll Filtrades (create_filtered_plots.py)
├── Pas 9: Convertir CSV a XLSX (convert_csv_to_xlsx.py)
└── Pas 10: Generar Tauler (generate_html_dashboard)
```

### Mòduls Principals

#### `functions/data_loader.py`
**Propòsit**: Càrrega i filtratge centralitzat de dades

**Característiques Clau**:
- Carrega dades de radar (CSV) i pla de vol (Excel)
- Filtra vols només a pistes estudiades (24L, 06R)
- Gestiona indicatius duplicats amb assignació d'ID únics
- **Emparellament geomètric de pistes**: Utilitza coordenades de llindar per assignar correctament els vols a les pistes
- Divideix traces de radar basant-se en intervals de temps (>30 minuts)

**Funció Principal**:
```python
load_and_filter_data(radar_path, plan_path, verbose=True)
# Retorna: (df_radar_filtered, df_plan_filtered)
```

**Gestió d'Indicatius Duplicats**:
1. Ordena el pla de vol per data/hora
2. Assigna IDs únics (p.ex., `ICC03_1`, `ICC03_2`)
3. Divideix dades de radar per intervals de temps
4. **Emparella geomètricament** traces de radar amb entrades del pla de vol per pista
5. Filtra sortides de pistes no estudiades

#### `functions/geo_utils.py`
**Propòsit**: Càlculs geogràfics

**Funcions Clau**:
- `haversine_distance(lat1, lon1, lat2, lon2)`: Calcular distància entre coordenades
- `xy_to_latlon(x, y)`: Convertir coordenades XY locals a Lat/Lon
- `calculate_heading(lat1, lon1, lat2, lon2)`: Calcular rumb entre punts
- `point_in_square(lat, lon, corners)`: Comprovar si un punt està dins d'una àrea quadrada

#### `functions/reporting.py`
**Propòsit**: Generar visualitzacions i informes estadístics

**Funcions Clau**:
- `plot_distance_distributions(master)`: Histogrames de distàncies TWR/TMA amb zones de violació
- `plot_violation_rates(master)`: Gràfics de barres de taxes de violació per pista
- `plot_twr_vs_tma_scatter(master)`: Diagrama de dispersió comparant distàncies TWR vs TMA
- `generate_summary_statistics(master)`: Calcular estadístiques agregades

#### `scripts/create_filtered_plots.py`
**Propòsit**: Generar visualitzacions de monitor de soroll amb filtratge geogràfic

**Funcions Clau**:
- `create_noise_distance_histogram()`: Histograma de distàncies mínimes
- `create_noise_distance_distribution()`: Distribució estadística (KDE)
- `create_noise_compliance_bar()`: Taxes de compliment per categoria de distància

#### `functions/noise_monitor.py`
**Propòsit**: Analitzar proximitat d'aeronaus al monitor de soroll

**Funcions Clau**:
- `analyze_noise_monitor(df_radar, df_plan)`: Trobar punt d'aproximació més proper per cada vol
- Calcula distància i altitud al punt més proper
- Utilitza distància haversine per precisió

---

## Formats de Dades

### Fitxers d'Entrada

#### 1. Dades de Radar (`Inputs/P3_04h_08h_with_xy.csv`)

**Format**: CSV amb les següents columnes:

| Columna | Tipus | Descripció |
|---------|-------|------------|
| `TI` | string | Indicatiu de l'aeronau |
| `Time` | HH:MM:SS | Marca temporal del punt de radar |
| `LAT` | float | Latitud (graus) |
| `LON` | float | Longitud (graus) |
| `H(ft)` | int | Altitud (peus) |
| `X` | float | Coordenada X local (metres) |
| `Y` | float | Coordenada Y local (metres) |
| `thr_distance_nm` | float | Distància des del llindar (NM) |
| `ATCZone` | string | Zona ATC (TWR/TMA) |

**Mostreig**: Intervals d'1 segon

#### 2. Pla de Vol (`Inputs/P3_DEP_LEBL.xlsx`)

**Format**: Excel amb les següents columnes:

| Columna | Tipus | Descripció |
|---------|-------|------------|
| `Indicativo` | string | Indicatiu de l'aeronau |
| `PistaDesp` | string | Pista de sortida (p.ex., LEBL-24L) |
| `Fecha` | date | Data de sortida |
| `Hora` | time | Hora de sortida programada |
| `TipoAeronave` | string | Tipus d'aeronau (codi OACI) |
| `Estela` | string | Categoria de turbulència de estela (L/M/H/J) |
| `Destino` | string | Aeroport de destinació |

### Fitxers de Sortida

#### Fitxers d'Anàlisi (CSV + XLSX)

Tots els fitxers d'anàlisi estan disponibles en format CSV i Excel:

1. **`master_events.csv/xlsx`**
   - Conjunt de dades complet amb totes les mètriques calculades
   - Columnes: indicatiu, pista, distàncies, violacions, info viratge, IAS, dades soroll

2. **`violations_analysis.csv/xlsx`**
   - Registres detallats de violacions
   - Columnes: parella de vols, distància, tipus de violació, severitat

3. **`turns_analysis.csv/xlsx`**
   - Resultats de detecció de viratges
   - Columnes: indicatiu, turn_lat, turn_lon, turn_alt_ft, heading_change, bcn_radial_distance_nm

4. **`ias_analysis.csv/xlsx`**
   - IAS a punts específics
   - Columnes: indicatiu, ias_850ft, ias_1500ft, ias_thr, alt_850ft, alt_1500ft

5. **`noise_monitor_analysis.csv/xlsx`**
   - Aproximació més propera al monitor de soroll
   - Columnes: indicatiu, min_distance_nm, altitude_at_closest_ft, lat_at_closest, lon_at_closest

6. **`summary_statistics.csv/xlsx`**
   - Estadístiques agregades per vol

7. **`dashboard/agg_runway_stats.csv/xlsx`**
   - Estadístiques agregades per pista

8. **`dashboard/fact_violations.csv/xlsx`**
   - Taula de fets de totes les violacions

#### Fitxers de Visualització

- **`Outputs/plots/*.png`**: Visualitzacions estadístiques
  - **Separació**: `separation_evolution.png` (Temps vs Distància)
  - **Viratges**: `turn_altitude_histogram.png` (Alçada inici viratge)
  - **IAS**: `ias_histogram_thr.png`, `ias_histogram_850.png`, `ias_histogram_1500.png`
  - **Llindar**: `alt_histogram_thr.png` (Alçada al llindar)
  - Histogrames de distàncies TWR/TMA
  - Gràfics de barres de taxes de violació
  - Diagrames de dispersió TWR vs TMA
  - Histograma i distribució de distància de soroll
  - Gràfic de barres de compliment de soroll

- **`Outputs/interactive_map.html`**: Mapa interactiu Folium
  - Trajectòries de vol per pista
  - Punts d'inici de viratge
  - Ubicació del monitor de soroll
  - Controls de capes per filtrar

- **`Outputs/turn_starts.kml`**: Fitxer Google Earth amb punts de viratge

#### Informes

- **`Outputs/violations_summary.txt`**: Resum de text de violacions

---

## Funcions Principals

### Detecció de Violacions

**Ubicació**: `scripts/analyze_violations.py`

**Estàndards de Separació**:
- **TWR (Torre)**: 3 NM mínim
- **TMA (Terminal)**: 3 NM mínim
- **Turbulència d'Estela**: Variable segons categories d'aeronaus (L/M/H/J)

**Lògica de Detecció**:
1. Per cada parella de vols consecutius a la mateixa pista:
2. Calcular distància mínima a zones TWR i TMA
3. Comprovar contra estàndards de separació
4. Marcar violacions amb nivells de severitat

### Detecció de Viratges

**Ubicació**: `scripts/analyze_turns.py`

**Criteris de Detecció**:
- Canvi de rumb > 5 graus
- Altitud > 850 ft
- Dins de 10 NM del VOR BCN

**Sortida**: Punt d'inici de viratge (lat/lon), altitud, canvi de rumb

### Anàlisi IAS

**Ubicació**: `scripts/analyze_ias.py`

**Punts de Mesura**:
- Al creuar el llindar (THR)
- A 850 ft d'altitud
- A 1500 ft d'altitud

**Mètode**: Interpolació de dades de radar (mostreig 1s)

### Anàlisi Monitor de Soroll

**Ubicació**: `scripts/analyze_noise_monitor.py`

**Ubicació del Monitor**: 
- Lat: 41.2971°N
- Lon: 2.0785°E

**Anàlisi**: Troba el punt d'aproximació més proper per cada vol

---

## Configuració

### Constants (`constants.py`)

```python
# Llindars de Pista
THR_24L_LAT = 41.292194  # 41°17'31.99"N
THR_24L_LON = 2.103280   # 2°06'11.81"E
THR_06R_LAT = 41.282311  # 41°16'56.32"N
THR_06R_LON = 2.074350   # 2°04'27.66"E

# Monitor de Soroll
MONITOR_LAT = 41.2971
MONITOR_LON = 2.0785

# Estàndards de Separació
TWR_MIN_SEPARATION_NM = 3.0
TMA_MIN_SEPARATION_NM = 3.0

# Separació Turbulència d'Estela (NM)
WAKE_SEPARATION = {
    ('J', 'J'): 6, ('J', 'H'): 7, ('J', 'M'): 8, ('J', 'L'): 9,
    ('H', 'H'): 4, ('H', 'M'): 5, ('H', 'L'): 6,
    ('M', 'M'): 3, ('M', 'L'): 5,
    ('L', 'L'): 3
}
```

### Pistes Permeses

Només s'analitzen vols d'aquestes pistes:
- `LEBL-24L`
- `LEBL-06R`

Totes les altres pistes (24R, 06L, 25L, 25R, 07L, 07R, etc.) es **filtren automàticament**.

---

## Resolució de Problemes

### Problema: Veig vols de pistes no estudiades al mapa

**Solució**: 
1. El fitxer del mapa pot estar en memòria cau. Regenera executant `python main.py`
2. Refresca el navegador amb força (Ctrl+F5 o Cmd+Shift+R)
3. Verifica que el filtratge funciona: `python scripts/check_flights.py`

### Problema: Indicatius duplicats mostren pista incorrecta

**Solució**: 
- L'algoritme d'emparellament geomètric assigna automàticament els vols a la pista correcta segons la seva posició de sortida real
- Si els problemes persisteixen, comprova que `constants.py` té les coordenades de llindar correctes

### Problema: Dades que falten als fitxers d'anàlisi

**Solució**:
- Comprova que els fitxers d'entrada existeixen al directori `Inputs/`
- Verifica que els formats de fitxer coincideixen amb els esquemes esperats
- Comprova la sortida de consola per missatges d'error

### Problema: El pipeline falla durant l'execució

**Solució**:
1. Comprova la versió de Python (3.8+ requerit)
2. Verifica que totes les dependències estan instal·lades
3. Comprova l'espai de disc al directori `Outputs/`
4. Revisa els missatges d'error a la consola

---

## Accés al Tauler

Després d'executar el pipeline, obre `dashboard.html` en un navegador web per accedir a:
- Mapes interactius
- Informes d'anàlisi (descàrregues CSV i Excel)
- Visualitzacions estadístiques
- Estadístiques resumides

---

## Notes Tècniques

### Emparellament Geomètric de Pistes

El pipeline utilitza un algoritme sofisticat d'emparellament geomètric per indicatius duplicats:

1. **Divisió basada en temps**: Les traces de radar es divideixen quan hi ha intervals > 30 minuts
2. **Detecció geomètrica**: El primer punt de cada traça es compara amb els llindars de pista
3. **Càlcul de distància**: Distància euclidiana quadrada a THR_24L i THR_06R
4. **Assignació de pista**: Traça emparellada amb el llindar més proper
5. **Emparellament amb pla**: Traça de radar emparellada amb entrada del pla de vol amb la mateixa pista
6. **Alternativa**: Si les pistes coincideixen, s'utilitza l'ordenació basada en temps

Això assegura una classificació correcta fins i tot quan els vols surten fora de l'ordre programat.

### Qualitat de Dades

- **Dades de radar**: Mostreig d'1 segon proporciona alta resolució temporal
- **Interpolació**: Utilitzada per anàlisi IAS a altituds específiques
- **Filtratge**: Eliminació automàtica de sortides de pistes no estudiades
- **Validació**: Comprovacions integrades per consistència de dades

---

## Suport

Per problemes o preguntes:
1. Consulta aquest README
2. Revisa la sortida de consola per missatges d'error
3. Verifica els formats de dades d'entrada
4. Comprova el directori `Outputs/` per registres detallats

---

**Generat per**: Pipeline d'Anàlisi PGTA Projecte 3  
**Última Actualització**: 2025-11-30
