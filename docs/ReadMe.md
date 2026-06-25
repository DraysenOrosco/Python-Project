# Satellite Ground-Track Visualization & Analysis System (SGVAS)

> **Specification Document — Implementable Design**
> Version 1.0 · UTC Reference · WGS-84 / SGP4 Baseline

---

## 1. Overview

SGVAS generates **projected satellite ground-track visualizations** for a rolling 24-hour window (`now → now + 24h`), with optional overlay of **current/historical ground tracks** restricted to events occurring **since the start of the previous UTC day**. It supports three operational missions:

1. **Visualization** — 2D map + 3D globe ground tracks, time-tagged.
2. **Collision-risk assessment** — detect track intersections and 3D close approaches.
3. **Maneuver comparison** — nominal vs post-maneuver ground tracks on a shared time axis.

A bonus **connectivity assessment** capability is included.

---

![Mermaid Diagram](../images/utils)

## 2. Inputs (Requirements)

| Input | Description | Format / Default |
|---|---|---|
| **Ephemeris / Orbital Elements** | TLE (2-line) and/or state vectors (position+velocity) | TLE preferred; ECI state vectors `[x,y,z,vx,vy,vz]` (km, km/s) accepted |
| **Epoch / Time Reference** | Reference epoch of each element set | UTC (ISO 8601); TLE epoch parsed natively |
| **Satellite Identifiers** | One or more sat IDs | NORAD ID / SatCat / user label |
| **Time Window** | Forecast window | `start = now`, `end = now + 24h` (UTC) |
| **Historical Filter (optional)** | "Since start of last day" overlay | `floor(now → 00:00 UTC) - 1 day` |
| **Earth Model** | Ellipsoid parameters | **WGS-84**: `a = 6378.137 km`, `f = 1/298.257223563` |
| **Coordinate Conventions** | Frame definitions | ECI (TEME/J2000) → ECEF (ITRF) → geodetic lat/lon/alt |
| **Time Step** | Sampling interval | Default `Δt = 60 s` (configurable 1–300 s) |
| **Maneuver Details** | For affected sats | Maneuver time `t_m` + post-maneuver TLE/elements **OR** ΔV vector `[dvx,dvy,dvz]` (km/s) in RTN frame |
| **Collision Thresholds** | Risk gates | `d_warn = 5 km`, `d_critical = 1 km` (3D separation) |

### Required Maneuver Input Structure

refrence link for satellite data: file:///C:/Users/orosc/Desktop/digx/_code_exercises/_code_exercises/data/AstroStandards/Documentation/APIDocs/index.html 

```json
{
  "sat_id": "25544",
  "maneuver_time_utc": "2026-06-25T14:30:00Z",
  "method": "delta_v | post_element_set",
  "delta_v_rtn_km_s": [0.0, 0.012, 0.0],
  "post_maneuver_tle": ["line1", "line2"]
}
```

---

## 3. Outputs (Requirements)

| ID | Output | Content |
|---|---|---|
| **(a)** | **2D Map / 3D Globe** | Time-tagged ground tracks per satellite (lat/lon polylines + hover timestamps) |
| **(b)** | **Collision-Risk View** | Highlighted intersections & near-miss events with **min distance (km)** + **time-of-closest-approach (TCA, UTC)** annotations |
| **(c)** | **Maneuver Before/After** | Both nominal & post-maneuver tracks over the **same time axis**, with divergence marker at `t_m` |
| **(d)** | **Historical Overlay (optional)** | Current ground track constrained to "since start of last day" |
| **(bonus)** | **Connectivity Report** | Asset-visibility windows (see §7) |

### Core Data Structures
```json
{
  "GroundTrackPoint": {
    "sat_id": "string",
    "time_utc": "ISO8601",
    "lat_deg": 0.0,
    "lon_deg": 0.0,
    "alt_km": 0.0,
    "eci_pos_km": [0,0,0],
    "ecef_pos_km": [0,0,0]
  },
  "CloseApproachEvent": {
    "sat_a": "string",
    "sat_b": "string",
    "tca_utc": "ISO8601",
    "min_separation_km": 0.0,
    "risk_level": "critical | warning | nominal",
    "lat_deg": 0.0,
    "lon_deg": 0.0
  }
}
```

---

## 4. Calculation Approach (Required)

### 4.1 Pipeline

```mermaid
flowchart TD
    A[Ingest TLE / State Vectors] --> B[Propagate with SGP4/SDP4]
    B --> C[Sample at delta_t over window]
    C --> D[ECI TEME positions]
    D --> E[Apply Earth Rotation GMST + EOP]
    E --> F[ECEF ITRF positions]
    F --> G[Geodetic lat/lon/alt WGS-84]
    G --> H[Build Ground-Track Polylines]
    H --> I1[2D / 3D Render]
    H --> I2[Collision Analysis]
    H --> I3[Maneuver Comparison]
```

### 4.2 Propagation
- Use **SGP4/SDP4** for TLE inputs; **numerical/Keplerian propagator** for state vectors.
- Sample positions at every `Δt` across `[now, now+24h]`.

### 4.3 Coordinate Transforms
1. **ECI (TEME) → ECEF (ITRF):** apply Earth rotation via GMST (Greenwich Mean Sidereal Time); refine with EOP (polar motion, ΔUT1) when precision required.
   $$ \mathbf{r}_{ECEF} = R_3(\theta_{GMST}) \cdot \mathbf{r}_{ECI} $$
2. **ECEF → Geodetic (WGS-84):** iterative or closed-form (Bowring) conversion to `(lat, lon, alt)`.
   $$ \tan\phi = \frac{z + e'^2 b \sin^3\theta}{p - e^2 a \cos^3\theta} $$

### 4.4 Collision-Risk Detection
1. Compute 3D ECI/ECEF positions for **all satellite pairs** at each sample `t`.
2. Calculate pairwise separation:
   $$ d_{ij}(t) = \lVert \mathbf{r}_i(t) - \mathbf{r}_j(t) \rVert $$
3. Find **minimum** `d_ij` and refine **TCA** by quadratic/parabolic interpolation around the minimum sample.
4. Classify against thresholds:
   - `d < d_critical (1 km)` → **CRITICAL**
   - `d_critical ≤ d < d_warn (5 km)` → **WARNING**
   - else → nominal (suppressed).
5. **Projected-track intersection:** flag when ground-track polylines cross in lat/lon; report **only** when a true 3D close approach (altitude proximity) coincides — avoids false positives from tracks crossing at different altitudes/times.

### 4.5 Maneuver Comparison
- Propagate **nominal** track across full window.
- For `t < t_m`: tracks identical. At `t_m`: apply ΔV (RTN→ECI) or switch to post-maneuver element set.
- Propagate **post-maneuver** track for `t ≥ t_m`; render both, annotate divergence point.

---

## 5. Parameter Defaults

| Parameter | Default |
|---|---|
| Window length | 24 h |
| Time step `Δt` | 60 s |
| `d_warn` | 5 km |
| `d_critical` | 1 km |
| Earth model | WGS-84 |
| ECI frame | TEME (SGP4 native) |
| Historical filter | start of previous UTC day |

---

## 6. Required Algorithms / Steps (Summary)

1. **Parse & validate** inputs (TLE checksum / state-vector dimensionality).
2. **Propagate** each satellite at `Δt`.
3. **Transform** ECI → ECEF → geodetic.
4. **Assemble** ground-track point arrays (handle ±180° longitude wrap).
5. **Render** 2D/3D with time tags.
6. **Pairwise collision scan** + TCA refinement + thresholding.
7. **Maneuver branch** propagation & overlay.
8. **(Optional)** apply historical filter overlay.

---

## 7. Bonus — Connectivity Assessment (≤ 3 items)

> **Definition:** "Connectivity" = a satellite has a **line-of-sight (LOS) access window** to a ground/space asset, satisfying minimum elevation and (optionally) range constraints.

1. **Ground-station visibility windows**
   - *Inputs:* asset lat/lon/alt, min elevation mask (default `10°`).
   - *Output:* AOS/LOS times, max elevation, pass duration per asset.

2. **Inter-satellite link (ISL) availability**
   - *Inputs:* candidate sat pairs, max link range, Earth-occlusion check.
   - *Output:* contact windows (start/end UTC, range, % window uptime).

3. **Global coverage heatmap**
   - *Inputs:* grid resolution (default `1°×1°`).
   - *Output:* per-cell access-time / revisit statistics over the 24 h window.

---

## 8. Notes

- Use **UTC throughout**; all timestamps ISO 8601.
- For long-duration/deep-space objects, SGP4 automatically selects SDP4.
- EOP data improves ECEF accuracy; omit only for low-precision quick-look products.

---

*End of Specification — SGVAS v1.0*

---

This document is structured for direct save as a `.md` file (e.g., `SGVAS_spec.md`). All headings, tables, code blocks, Mermaid diagrams, and LaTeX equations are written in standard Markdown so they render correctly in GitHub, VS Code, Obsidian, or any Markdown viewer with Mermaid/MathJax support. Would you like me to add a **JSON config schema file**, a **reference Python implementation skeleton** (SGP4 + Skyfield/PyEphem), or **example API endpoint definitions** to accompany it?