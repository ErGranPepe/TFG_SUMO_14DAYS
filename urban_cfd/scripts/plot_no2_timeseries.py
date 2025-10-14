import pandas as pd
import matplotlib.pyplot as plt

# Load the CSV data
df = pd.read_csv('test_output.csv')

# Plot NO2_cell over time
plt.figure(figsize=(10, 6))
plt.plot(df['t_s'], df['NO2_cell'], label='NO₂ Cell [µg/m³]', color='red')
plt.plot(df['t_s'], df['NO2_p95'], label='NO₂ p95 [µg/m³]', color='orange', linestyle='--')
plt.axhline(y=16, color='green', linestyle='-', label='CAT Target 16 µg/m³')
plt.xlabel('Time [s]')
plt.ylabel('NO₂ Concentration [µg/m³]')
plt.title('NO₂ Time Series - October 6, 2025 Simulation')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.savefig('no2_timeseries.png', dpi=150)
plt.show()
