import os
import pandas as pd

# --- PLUMBING (load frozen 8,760-hour dataset) ---
csv_path = os.path.join(os.path.dirname(__file__), "delhi_microgrid_8760.csv")
df = pd.read_csv(csv_path)

# Fixed battery parameters (identical in Session 3's PuLP model)
E_MAX = 20.0    # kWh
E_MIN = 2.0     # kWh
E_INIT = 10.0   # kWh
P_MAX = 5.0     # kW
ETA = 0.90      # one-way efficiency

# Trackers
no_batt_bill = 0.0
dumb_bill = 0.0
E = E_INIT
E_history = []

# --- YOUR TURN: write the 8,760-hour simulation loop ---
for i in range(len(df)):
    solar = df["solar_kw"].iloc[i]
    load = df["load_kw"].iloc[i]
    buy_p = df["buy_price"].iloc[i]
    sell_p = df["sell_price"].iloc[i]

    net = solar - load   # > 0 means surplus solar, < 0 means deficit

    # TODO 1: Update `no_batt_bill` for this hour (buy cost minus sell revenue)
    if net>0:
        no_batt_bill-=net*sell_p
    else:
        no_batt_bill+=-net*buy_p
        # TODO 2: Dumb battery controller (if net > 0: charge + sell leftover;
    #         else: discharge + buy leftover).
    #         Remember all 3 limits on p_ch / p_dis, update `E`, and update `dumb_bill`.
    if net>0:
        p_ch=min(net,P_MAX,(E_MAX-E)/ETA)
        E=E+ETA*p_ch
        p_sell=net-p_ch
        
        dumb_bill=dumb_bill-p_sell*sell_p
    else:
        p_dis=min(-net,P_MAX,(E-E_MIN)*ETA)
        E=E-p_dis/ETA
        p_buy=-net-p_dis
        dumb_bill=dumb_bill+p_buy*buy_p
    # TODO 3: Append current `E` to `E_history`
    E_history.append(E)
    

# --- PLUMBING (results + physics sanity check) ---
print(f"Annual Bill (No Battery):   Rs {no_batt_bill:,.2f}")
print(f"Annual Bill (Dumb Battery): Rs {dumb_bill:,.2f}")
print(f"Dumb Battery Savings:       Rs {no_batt_bill - dumb_bill:,.2f}")
print(f"\nBattery SoC check -> Min: {min(E_history):.4f} kWh | Max: {max(E_history):.4f} kWh | End: {E_history[-1]:.4f} kWh")
