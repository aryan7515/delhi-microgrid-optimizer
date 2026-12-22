import os
import random
import pandas as pd
import matplotlib.pyplot as plt

# --- PLUMBING (provided) ---
SOLAR_CSV = r"C:\Users\cprsa\OneDrive\Desktop\microgrid\data\delhi_solar.csv"
df = pd.read_csv(SOLAR_CSV, comment="#")

# Convert UTC timestamps to IST (+5h 30m)
if "local_time" in df.columns:
    df["ist_time"] = pd.to_datetime(df["local_time"])
else:
    df["ist_time"] = pd.to_datetime(df["time"]) + pd.Timedelta(hours=5, minutes=30)

# Base 24-hour building load shape (kW), index 0 = 12 AM ... index 23 = 11 PM
hourly_shape = [
    2.5, 2.2, 2.0, 2.0, 2.0, 2.2,   # 00:00 - 05:00
    3.0, 4.2, 5.0, 4.8, 4.5, 4.5,   # 06:00 - 11:00
    4.8, 5.0, 5.2, 5.5, 6.0, 7.2,   # 12:00 - 17:00
    8.5, 9.2, 9.0, 8.2, 6.5, 4.0    # 18:00 - 23:00
]

random.seed(42)
load_list = []
buy_list = []
sell_list = [3.00] * len(df)  # Simplified export feed-in rate (Rs/kWh)

# --- YOUR TURN: write ~15 lines inside this loop ---
for i in range(len(df)):
    hr = df["ist_time"].iloc[i].hour    # integer 0 to 23
    mo = df["ist_time"].iloc[i].month   # integer 1 to 12
    if mo>=4 and mo<=9:
        season=1.35
    elif mo in [12,1,2]:
        season=0.85
    else:
        season=1
    
    # TODO 1: Set `season` multiplier:
    #         1.35 for Apr-Sep, 0.85 for Dec-Feb, 1.00 otherwise
    load_kw=hourly_shape[hr]*season*random.uniform(0.92,1.08)
    load_list.append(load_kw)
    # TODO 2: Compute `load_kw` = hourly_shape[hr] * season * random.uniform(0.92, 1.08)
    #         Append round(load_kw, 3) to load_list
    if mo>=5 and mo<=9:
        if (hr>=14 and hr<17)or hr in [22,23,0]:
            buy_price=10.20
        elif hr>=4 and hr<10:
            buy_price=6.8
        else:
            buy_price=8.5
    else:
        buy_price=8.5
    buy_list.append(buy_price)
            
    
        
        
    # TODO 3: Set `buy_price` using the real DERC ToD schedule above (base = 8.50)
    #         Watch out for the midnight wrap-around on 22:00-01:00!
    #         Append buy_price to buy_list

    

# --- PLUMBING (save + sanity-check plot) ---
out = pd.DataFrame({
    "ist_time": df["ist_time"],
    "solar_kw": df["electricity"],
    "load_kw": load_list,
    "buy_price": buy_list,
    "sell_price": sell_list,
})

save_path = os.path.join(os.path.dirname(__file__), "delhi_microgrid_8760.csv")
out.to_csv(save_path, index=False)
print(f"Saved {len(out)} rows to: {save_path}")

# Quick sanity check: count of hours at each tariff tier
print("\nHours per buy_price tier:")
print(out["buy_price"].value_counts().sort_index())

# 48-hour May plot (uses real IST timestamps on the x-axis)
sample = out.iloc[3000:3048]
plt.figure(figsize=(10, 4))
plt.plot(sample["ist_time"], sample["solar_kw"], label="Solar (kW)", color="orange")
plt.plot(sample["ist_time"], sample["load_kw"], label="Building Load (kW)", color="crimson")
plt.title("48-Hour Sanity Check (May): Solar vs. Building Load (IST)")
plt.ylabel("Power (kW)")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()
