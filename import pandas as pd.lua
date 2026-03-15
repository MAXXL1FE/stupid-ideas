import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("supply_dataset_20_items.csv")

x = df["ItemID"]
onhand = df["OnHand"]
reorder = df["ReorderPoint"]

plt.figure(figsize=(12,5))
plt.plot(x, onhand, marker="o", label="OnHand")
plt.plot(x, reorder, marker="o", label="ReorderPoint")
plt.title("Stock Levels vs Reorder Point (20 Items)")
plt.xlabel("ItemID")
plt.ylabel("Units")
plt.xticks(rotation=45)
plt.legend()
plt.tight_layout()
plt.show()
