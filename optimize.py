import time
import pandas as pd
import pulp

# 1. Load verified 8760-hour dataset
df = pd.read_csv("delhi_microgrid_8760.csv")
T = len(df)

solar = df["solar_kw"].to_numpy()
load = df["load_kw"].to_numpy()
buy_p = df["buy_price"].to_numpy()
sell_p = df["sell_price"].to_numpy()

# 2. Battery parameters (must match baseline.py exactly)
E_MAX = 20.0
E_MIN = 2.0
E_INIT = 10.0
P_MAX = 5.0
ETA = 0.90

NO_BATT_BILL = 302601.06
DUMB_BILL = 299991.04

# 3. Initialize LP model
t0 = time.time()
prob = pulp.LpProblem("Delhi_Microgrid_Dispatch", pulp.LpMinimize)

# Decision variables
p_buy = pulp.LpVariable.dicts("p_buy", range(T), lowBound=0)
p_sell = pulp.LpVariable.dicts("p_sell", range(T), lowBound=0)
p_ch = pulp.LpVariable.dicts("p_ch", range(T), lowBound=0, upBound=P_MAX)
p_dis = pulp.LpVariable.dicts("p_dis", range(T), lowBound=0, upBound=P_MAX)
E = pulp.LpVariable.dicts("E", range(T + 1), lowBound=E_MIN, upBound=E_MAX)

# TODO 1: Objective function — minimize total annual net electricity cost
#         Hint: use pulp.lpSum(...) over t in range(T) for (buy cost - sell revenue)
prob+=pulp.lpSum((p_buy[t]*buy_p[t])- (p_sell[t]*sell_p[t]) for t in range(T))

# TODO 2: Initial and cyclic boundary conditions on E[0] and E[T]
#         Lock both to E_INIT so PuLP can't drain free starting energy
prob+=E[0]==E_INIT
prob+=E[T]==E_INIT


# Hourly physics constraints
for t in range(T):
    # TODO 3: Power balance at hour t
    #         (total power supplied to bus == total power consumed/exported from bus)
    prob+=p_buy[t]+p_dis[t]+solar[t]==p_sell[t]+p_ch[t]+load[t]

    # TODO 4: Battery SoC update from E[t] to E[t + 1] (include ETA on both charge & discharge)
    prob += E[t+1] == E[t] + (ETA * p_ch[t]) - ((1 / ETA) * p_dis[t])

# 4. Solve
status = prob.solve(pulp.PULP_CBC_CMD(msg=False))
elapsed = time.time() - t0

print(f"Solver Status: {pulp.LpStatus[status]} (solved in {elapsed:.2f} s)")
if pulp.LpStatus[status] != "Optimal":
    raise RuntimeError("Optimization failed — check your constraints!")

opt_bill = pulp.value(prob.objective)
opt_savings = NO_BATT_BILL - opt_bill
extra_vs_dumb = DUMB_BILL - opt_bill

print(f"Annual Bill (No Battery):   Rs {NO_BATT_BILL:,.2f}")
print(f"Annual Bill (Dumb Battery): Rs {DUMB_BILL:,.2f}")
print(f"Annual Bill (PuLP Optimal): Rs {opt_bill:,.2f}")
print(f"Total Savings vs No Batt:   Rs {opt_savings:,.2f} ({opt_savings / NO_BATT_BILL * 100:.2f}%)")
print(f"Extra Savings vs Dumb:      Rs {extra_vs_dumb:,.2f}")

# 5. Physical integrity checks (never trust a solver blindly)
p_ch_val = [pulp.value(p_ch[t]) for t in range(T)]
p_dis_val = [pulp.value(p_dis[t]) for t in range(T)]
p_buy_val = [pulp.value(p_buy[t]) for t in range(T)]
p_sell_val = [pulp.value(p_sell[t]) for t in range(T)]
E_val = [pulp.value(E[t]) for t in range(T + 1)]

simul_charge_dis = sum(1 for c, d in zip(p_ch_val, p_dis_val) if c > 1e-4 and d > 1e-4)
simul_buy_sell = sum(1 for b, s in zip(p_buy_val, p_sell_val) if b > 1e-4 and s > 1e-4)

print(f"\nPhysics Check:")
print(f"  SoC -> Min: {min(E_val):.4f} | Max: {max(E_val):.4f} | Start: {E_val[0]:.4f} | End: {E_val[-1]:.4f}")
print(f"  Simultaneous charge & discharge hours: {simul_charge_dis}")
print(f"  Simultaneous grid buy & sell hours:    {simul_buy_sell}")

# 6. Save hourly optimal dispatch for Session 4 plotting
out = df.copy()
out["p_buy_kw"] = p_buy_val
out["p_sell_kw"] = p_sell_val
out["p_ch_kw"] = p_ch_val
out["p_dis_kw"] = p_dis_val
out["soc_kwh"] = E_val[:-1]
out.to_csv("optimal_dispatch.csv", index=False)
print("\nSaved hourly results to optimal_dispatch.csv")
