import os
import numpy as np
import pandas as pd
import pulp
import matplotlib.pyplot as plt

os.makedirs("figures", exist_ok=True)

# 1. Load dataset & extract time features
df = pd.read_csv("delhi_microgrid_8760.csv")
dt = pd.to_datetime(df["ist_time"])
months = dt.dt.month.to_numpy()
hours = dt.dt.hour.to_numpy()

solar = df["solar_kw"].to_numpy()
load = df["load_kw"].to_numpy()
sell_p = df["sell_price"].to_numpy()

# System & economic parameters
E_MAX, E_MIN, E_INIT, P_MAX, ETA = 20.0, 2.0, 10.0, 5.0, 0.90
BASE_RATE = 8.50
BATTERY_CAPEX = 250_000.0  # Rs. 2.5 lakh installed (~Rs. 12,500/kWh for 20 kWh LFP)


def build_tariff(months, hours, spread, year_round=False):
    """Return 8760-element buy_price array for a given +/- ToU spread."""
    buy_p = np.full(len(months), BASE_RATE, dtype=float)
    peak_price = BASE_RATE * (1.0 + spread)
    offpeak_price = BASE_RATE * (1.0 - spread)

    #objective:calculating the buy price 
    
    for i in range(len(months)):
        m=months[i]
        if year_round or 5<=m<=9:
            if hours[i] in [14,15,16,22,23,0]:
                buy_p[i]=peak_price
            elif 4<=hours[i]<=9:
                buy_p[i]=offpeak_price
     


    assert np.all(buy_p > sell_p), "Unbounded LP risk: buy_price dropped <= sell_price!"
    return buy_p


def solve_dispatch(buy_p):
    """Solve 8760h LP dispatch and return optimal annual net bill (Rs.)."""
    T = len(solar)
    prob = pulp.LpProblem("Sensitivity_LP", pulp.LpMinimize)

    p_buy = pulp.LpVariable.dicts("p_buy", range(T), lowBound=0)
    p_sell = pulp.LpVariable.dicts("p_sell", range(T), lowBound=0)
    p_ch = pulp.LpVariable.dicts("p_ch", range(T), lowBound=0, upBound=P_MAX)
    p_dis = pulp.LpVariable.dicts("p_dis", range(T), lowBound=0, upBound=P_MAX)
    E = pulp.LpVariable.dicts("E", range(T + 1), lowBound=E_MIN, upBound=E_MAX)

    prob += pulp.lpSum(p_buy[t] * buy_p[t] - p_sell[t] * sell_p[t] for t in range(T))
    prob += E[0] == E_INIT
    prob += E[T] == E_INIT

    for t in range(T):
        prob += solar[t] + p_buy[t] + p_dis[t] == load[t] + p_sell[t] + p_ch[t]
        prob += E[t + 1] == E[t] + (ETA * p_ch[t]) - (p_dis[t] / ETA)

    status = prob.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[status] != "Optimal":
        raise RuntimeError(f"Solver failed: {pulp.LpStatus[status]}")
    return pulp.value(prob.objective)


# 2. Run sensitivity sweep (takes ~15-20 seconds total)
spreads = [0.00, 0.10, 0.20, 0.35, 0.50, 0.60]
results = []

for year_round in [False, True]:
    policy = "Year-Round ToU" if year_round else "May-Sep Only (DERC)"
    for s in spreads:
        buy_p = build_tariff(months, hours, s, year_round=year_round)
        opt_bill = solve_dispatch(buy_p)

        #  Computing `no_batt_bill`,savings and payback years
        
        net=load-solar
        grid_import=np.maximum(net,0)
        grid_export=np.maximum(-net,0)
        no_batt_bill=(grid_import*buy_p-grid_export*sell_p).sum()
        savings=no_batt_bill-opt_bill
        payback_yrs=BATTERY_CAPEX/savings

        # Built-in sanity check against Session 3 baseline (May-Sep +/-20%)
        if (not year_round) and abs(s - 0.20) < 1e-6:
            assert abs(savings - 7003.71) < 1.0, f"Baseline mismatch! Got Rs {savings:.2f}"

        results.append({
            "policy": policy,
            "spread_pct": int(s * 100),
            "savings_rs": round(savings, 2),
            "payback_yrs": round(payback_yrs, 1),
        })
        print(f"{policy:20s} | +/-{int(s*100):2d}% | Savings: Rs {savings:9,.2f} | Payback: {payback_yrs:5.1f} yrs")

res_df = pd.DataFrame(results)

# 3. Plot sensitivity curves
plt.figure(figsize=(10, 5.5))
for policy, style, color in [
    ("May-Sep Only (DERC)", "o-", "crimson"),
    ("Year-Round ToU", "s-", "steelblue"),
]:
    sub = res_df[res_df["policy"] == policy]
    plt.plot(sub["spread_pct"], sub["savings_rs"], style, color=color, linewidth=2.2, markersize=7, label=policy)

# Highlight current DERC point (+/-20% May-Sep) and 10-year payback target
plt.axvline(20, color="gray", linestyle=":", linewidth=1.2, label="Current DERC Spread (+/-20%)")
plt.axhline(BATTERY_CAPEX / 10.0, color="darkgreen", linestyle="--", linewidth=1.5,
            label="10-Yr Payback Target (Rs. 25,000/yr @ Rs. 2.5L CAPEX)")

plt.xlabel("ToU Price Spread (+/- % around Rs. 8.50/kWh)")
plt.ylabel("Annual Battery Savings (Rs./year)")
plt.title("Delhi Microgrid Battery Viability: Annual Savings vs. ToU Tariff Spread")
plt.legend(loc="upper left", fontsize=9)
plt.grid(True, linestyle="--", alpha=0.4)
plt.tight_layout()
plt.savefig("figures/tou_sensitivity.png", dpi=200)
plt.close()
print("\nSaved figures/tou_sensitivity.png")
