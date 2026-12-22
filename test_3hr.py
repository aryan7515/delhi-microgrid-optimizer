


import pulp

# 1. INPUT DATA (plain Python lists for Morning, Afternoon, Evening)
hours = [0, 1, 2]
solar = [2, 12, 0]          # kW coming from roof
load = [6, 4, 12]           # kW needed by building
buy_price = [10, 10, 12]    # Rs per kWh from grid
sell_price = 3              # Rs per kWh sold to grid

# Battery specs
E_init = 6.0                # Starting energy (kWh)
E_min, E_max = 2.0, 18.0    # Safe battery limits (kWh)
P_max = 12.0                # Max charge/discharge speed (kW)
eta = 0.90                  # 90% one-way efficiency

# 2. CREATE AN EMPTY OPTIMIZATION PROBLEM
prob = pulp.LpProblem("Solar_Battery_Test", pulp.LpMinimize)

# 3. CREATE THE UNKNOWNS (numbers PuLP is allowed to choose for each hour)
# Think of each list below as [x_0, x_1, x_2] in algebra
p_buy = [pulp.LpVariable(f"buy_{t}", lowBound=0) for t in hours]
p_sell = [pulp.LpVariable(f"sell_{t}", lowBound=0) for t in hours]
p_ch = [pulp.LpVariable(f"ch_{t}", lowBound=0, upBound=P_max) for t in hours]
p_dis = [pulp.LpVariable(f"dis_{t}", lowBound=0, upBound=P_max) for t in hours]
E = [pulp.LpVariable(f"E_{t}", lowBound=E_min, upBound=E_max) for t in hours]

# 4. SET THE GOAL (minimize total electricity bill across all 3 hours)
prob += pulp.lpSum(buy_price[t] * p_buy[t] - sell_price * p_sell[t] for t in hours)

# 5. ADD THE RULES FOR EVERY HOUR
for t in hours:
    # Rule A: Power Balance (Energy In == Energy Out)
    prob += solar[t] + p_buy[t] + p_dis[t] == load[t] + p_sell[t] + p_ch[t]

    # Rule B: Battery Bucket Update
    prev_E = E_init if t == 0 else E[t - 1]
    prob += E[t] == prev_E + (eta * p_ch[t]) - ((1 / eta) * p_dis[t])
print(prob)
# 6. SOLVE IT (msg=0 hides messy solver logs)
prob.solve(pulp.PULP_CBC_CMD(msg=0))

# 7. PRINT THE RESULTS (.varValue reads the final number PuLP picked)
print(f"Status: {pulp.LpStatus[prob.status]}")
print(f"Total Minimum Bill: Rs {pulp.value(prob.objective):.2f}\n")

for t in hours:
    print(
        f"Hour {t+1} | Buy: {p_buy[t].varValue:5.2f} kW | "
        f"Charge: {p_ch[t].varValue:5.2f} kW | "
        f"Discharge: {p_dis[t].varValue:5.2f} kW | "
        f"Battery End: {E[t].varValue:5.2f} kWh"
    )


            







    
