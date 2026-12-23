import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

os.makedirs("figures", exist_ok=True)

# 1. Load optimal dispatch results
df = pd.read_csv("optimal_dispatch.csv")
df["dt"] = pd.to_datetime(df["ist_time"])
df["month"] = df["dt"].dt.month

# ---------------------------------------------------------
# PLOT 1: 48-Hour Summer Dispatch Profile (June 5-6)
# ---------------------------------------------------------
# TODO 1: Slice 48 consecutive hours (June 5-6) from `df` into `sub`
#         Hint: filter with (df["dt"] >= "2023-06-05") & (df["dt"] < "2023-06-07")
#         and call .reset_index(drop=True) so row index is 0..47
sub = df[(df["dt"].dt.month == 6) & (df["dt"].dt.day.isin([5, 6]))].reset_index(drop=True)


hours = np.arange(len(sub))

fig, (ax1, ax2) = plt.subplots(
    2, 1, figsize=(12, 7), sharex=True, gridspec_kw={"height_ratios": [1.4, 1]}
)

# Shade ToU windows on both panels (Off-Peak = green, Peak = red)
for ax in (ax1, ax2):
    for h in hours:
        price = sub.loc[h, "buy_price"]
        if price < 7.0:
            ax.axvspan(h, h + 1, color="green", alpha=0.10)
        elif price > 10.0:
            ax.axvspan(h, h + 1, color="red", alpha=0.12)

# Top panel: Power flows (kW)
ax1.plot(hours, sub["load_kw"], label="Load", color="black", linewidth=1.8)
ax1.plot(hours, sub["solar_kw"], label="Solar PV", color="orange", linewidth=1.8)
ax1.bar(hours, sub["p_ch_kw"], width=0.8, align="edge", label="Battery Charge", color="steelblue", alpha=0.7)
ax1.bar(hours, -sub["p_dis_kw"], width=0.8, align="edge", label="Battery Discharge", color="crimson", alpha=0.7)
ax1.axhline(0, color="gray", linewidth=0.8)
ax1.set_ylabel("Power (kW)")
ax1.set_title("48-Hour Optimal Summer Microgrid Dispatch (June 5-6, Delhi DERC ToU)", pad=32)
ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=4, fontsize=9)
ax1.grid(axis="y", linestyle="--", alpha=0.4)

# TODO 2: Bottom panel (ax2) — plot battery SoC (`sub["soc_kwh"]`) vs `hours`
#         Add horizontal dashed lines at E_MIN (2.0) and E_MAX (20.0),
#         set y-label to "Battery SoC (kWh)", set y-limits to (0, 22), and turn on legend + y-grid.
ax2.plot(hours, sub["soc_kwh"], label="Battery SoC", color="darkgreen", linewidth=2.0)
ax2.axhline(2.0, color="gray", linestyle="--", linewidth=1.0, label="E_MIN (2 kWh)")
ax2.axhline(20.0, color="black", linestyle="--", linewidth=1.0, label="E_MAX (20 kWh)")
ax2.set_ylabel("Battery SoC (kWh)")
ax2.set_ylim(0, 22)
ax2.set_xlim(0,48)
ax2.set_xticks(range(0,49,6))
ax2.legend(loc="upper right", fontsize=9)
ax2.grid(axis="y", linestyle="--", alpha=0.4)


ax2.set_xlabel("Hour (0 = June 5 00:00 IST | Green = Off-Peak Rs. 6.80, Red = Peak Rs. 10.20)")
plt.tight_layout()
plt.savefig("figures/summer_dispatch_48h.png", dpi=200)
plt.close()

# ---------------------------------------------------------
# PLOT 2: Monthly Savings Breakdown (Jan-Dec)
# ---------------------------------------------------------
# TODO 3: Add three columns to `df`:
#         1) `opt_cost`: hourly net bill under PuLP optimal dispatch
#         2) `no_batt_cost`: hourly net bill with NO battery (based on load_kw - solar_kw)
#         3) `savings`: no_batt_cost - opt_cost
#         Hint: np.maximum(net, 0) separates grid imports from exports cleanly.
net=df["load_kw"]-df["solar_kw"]
grid_import=np.maximum(net,0)
grid_export=np.maximum(-net,0)
df["no_batt_cost"]=grid_import*df["buy_price"]-grid_export*df["sell_price"]
df["opt_cost"]=df["p_buy_kw"]*df["buy_price"]-df["p_sell_kw"]*df["sell_price"]
df["savings"]=df["no_batt_cost"]-df["opt_cost"]
# Built-in verification against Session 2 & 3 benchmarks
assert abs(df["no_batt_cost"].sum() - 302601.06) < 0.5, "No-battery total mismatch!"
assert abs(df["savings"].sum() - 7003.71) < 0.5, "Optimal savings total mismatch!"

monthly = df.groupby("month")["savings"].sum()
month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
colors = ["crimson" if m in [5, 6, 7, 8, 9] else "steelblue" for m in range(1, 13)]

plt.figure(figsize=(10, 5))
plt.bar(month_labels, monthly.values, color=colors, edgecolor="black", alpha=0.85)
plt.ylabel("Monthly Savings vs. No Battery (Rs.)")
plt.title("Monthly Optimal Battery Savings — DERC ToU Active Only in May-Sep (Red)")
plt.grid(axis="y", linestyle="--", alpha=0.4)
for i, v in enumerate(monthly.values):
    plt.text(i, v + 15, f"{v:.0f}", ha="center", fontsize=8.5)
plt.tight_layout()
plt.savefig("figures/monthly_savings.png", dpi=200)
plt.close()

print("Saved both plots to figures/. Open them and inspect every curve.")
