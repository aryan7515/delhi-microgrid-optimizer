# Delhi Solar + Li-Ion Battery Microgrid Dispatch Optimizer

An 8,760-hour Linear Programming (LP) dispatch optimizer for a grid-connected building microgrid in New Delhi, built with Python and PuLP to evaluate battery storage economics under Delhi Electricity Regulatory Commission (DERC) Time-of-Use (ToU) tariffs.

## Key Engineering Findings

* **Optimization beats greedy control by ~2.7×:** Global LP optimization increases annual battery savings from **₹2,610/yr** (rule-based self-consumption) to **₹7,004/yr** (**2.31%** total bill reduction) while solving all 8,760 hourly intervals in **~1.7 seconds**.
* **Pure arbitrage is unviable under current Delhi tariffs:** Even with perfect 365-day foresight, a 20 kWh LFP system (~₹2.5 lakh installed CAPEX) has a **35.7-year simple payback** under DERC's seasonal May–September ±20% ToU spread—well beyond battery calendar life.
* **Efficiency threshold & policy breakeven:** With 90% one-way efficiency ($\eta^2 = 0.81$ round-trip), grid arbitrage is mathematically unprofitable below a **±10.5% ToU spread**. Achieving a **10-year payback (₹25,000/yr)** requires either a **~±53% seasonal spread** or extending ToU **year-round at a ~±30% spread**.

## System & Model Formulation

| Parameter | Value | Notes |
| :--- | :--- | :--- |
| Solar PV Profile | 8,760 hr (IST) | New Delhi irradiance via Renewables.ninja (shifted UTC → IST) |
| Battery Capacity | 20.0 kWh (18.0 kWh usable) | LFP bounds: $E_{\min} = 2.0\text{ kWh}$, $E_{\max} = 20.0\text{ kWh}$, $E_0 = E_{8760} = 10.0\text{ kWh}$ |
| Inverter Limit & Efficiency | $\pm 5.0\text{ kW}$, $\eta = 0.90$ | 81% round-trip efficiency; cyclic end-of-year SoC lock |
| Tariff Structure (DERC ToU) | Base ₹8.50/kWh, Export ₹3.00/kWh | May–Sep: Off-peak ₹6.80 (`04:00–10:00`), Peak ₹10.20 (`14:00–17:00`, `22:00–01:00`) |

**LP Formulation (No Binary Variables Required):**
Because $p_{\text{buy}} > p_{\text{sell}}$ and $\eta < 1$, simultaneous charge/discharge and simultaneous grid import/export are strictly suboptimal and naturally resolve to **0 hours** without integer variables, keeping solve times under 2 seconds via CBC.

$$
\min \sum_{t=0}^{8759} \left( p_{\text{buy}}[t]\cdot c_{\text{buy}}[t] - p_{\text{sell}}[t]\cdot c_{\text{sell}}[t] \right)
$$

Subject to hourly power balance and battery state-of-charge dynamics:

$$
p_{\text{solar}}[t] + p_{\text{buy}}[t] + p_{\text{dis}}[t] = p_{\text{load}}[t] + p_{\text{sell}}[t] + p_{\text{ch}}[t]
$$

$$
E[t+1] = E[t] + \eta \cdot p_{\text{ch}}[t] - \frac{p_{\text{dis}}[t]}{\eta}
$$


## Results & Verification

| Dispatch Strategy | Annual Net Bill (₹) | Savings vs. No Battery | Bill Reduction |
| :--- | :---: | :---: | :---: |
| No Battery | 302,601 | — | — |
| Rule-Based Greedy (`baseline.py`) | 299,991 | ₹2,610 | 0.86% |
| **PuLP LP Optimal (`optimize.py`)** | **295,597** | **₹7,004** | **2.31%** |

**Physics Verification Checks (`optimize.py`):**
* SoC range: `[2.0000, 20.0000]` kWh (strictly within bounds)
* Cyclic boundary: `Start = 10.0000 kWh`, `End = 10.0000 kWh` (zero free starting energy)
* Simultaneous charge & discharge hours: `0` | Simultaneous grid buy & sell hours: `0`

### 48-Hour Summer Dispatch (June 5–6, IST)
![48-Hour Optimal Summer Dispatch](figures/summer_dispatch_48h.png)

### Monthly Savings Breakdown (Seasonal ToU vs. Flat Tariff)
![Monthly Optimal Battery Savings](figures/monthly_savings.png)

### Tariff Sensitivity & Payback Analysis
![ToU Sensitivity Analysis](figures/tou_sensitivity.png)

## Modeling Limitations & Future Work

* **Perfect foresight:** The LP provides a theoretical upper bound on savings; real-world Model Predictive Control (MPC) with imperfect load/solar forecasts would achieve slightly lower savings.
* **Synthetic building load & simplified tariff:** Load is modeled via a seasonal diurnal profile rather than smart-meter telemetry, and fixed/demand charges, diesel-backup value, and cycle-life degradation costs are excluded.

## Repository Structure & Quick Start

```text
├── prepare_data.py        # Aligns Renewables.ninja solar data to IST & builds tariff/load dataset
├── baseline.py            # Rule-based greedy self-consumption baseline
├── optimize.py            # 8,760-hour PuLP LP optimizer & physics verification checks
├── plot_dispatch.py       # Generates 48h summer dispatch and monthly savings plots
├── sensitivity.py         # Sweeps ToU spread (±0% to ±60%) across seasonal vs. year-round policies
├── delhi_microgrid_8760.csv
├── figures/               # Output visualizations
└── requirements.txt
├── test_3hr.py            # 3-hour LP sanity check verifying power balance & SoC constraints
