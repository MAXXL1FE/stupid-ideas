import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# -------------------------
# 1) Load data
# -------------------------
INPUT_CSV = "supply_dataset_20_items.csv"
df = pd.read_csv(INPUT_CSV).sort_values("ItemID").reset_index(drop=True)

item = df["ItemID"].astype(str).to_numpy()
x = np.arange(len(item))

onhand = df["OnHand"].to_numpy()
onorder = df["OnOrder"].to_numpy()
reorder = df["ReorderPoint"].to_numpy()
safety = df["SafetyStock"].to_numpy()
unitcost = df["UnitCost"].to_numpy()

position = onhand + onorder
onhand_value = onhand * unitcost

risk = onhand < reorder
w = 0.40

# -------------------------
# FIGURE 1: OnHand vs ReorderPoint (bars)
# -------------------------
plt.figure(figsize=(18, 7))
plt.bar(x - w/2, onhand, width=w, label="OnHand")
plt.bar(x + w/2, reorder, width=w, label="ReorderPoint")
plt.title("Figure 1: OnHand vs ReorderPoint (All 20 Items)")
plt.xlabel("ItemID")
plt.ylabel("Units")
plt.xticks(x, item, rotation=45, ha="right")
plt.grid(True, axis="y")
plt.legend()
plt.tight_layout()
plt.savefig("fig1_onhand_vs_reorder.png", dpi=300)
plt.show()

# -------------------------
# FIGURE 2: OnOrder vs SafetyStock (bars)
# -------------------------
plt.figure(figsize=(18, 7))
plt.bar(x - w/2, onorder, width=w, label="OnOrder")
plt.bar(x + w/2, safety, width=w, label="SafetyStock")
plt.title("Figure 2: OnOrder vs SafetyStock (All 20 Items)")
plt.xlabel("ItemID")
plt.ylabel("Units")
plt.xticks(x, item, rotation=45, ha="right")
plt.grid(True, axis="y")
plt.legend()
plt.tight_layout()
plt.savefig("fig2_onorder_vs_safety.png", dpi=300)
plt.show()

# -------------------------
# FIGURE 3: StockPosition vs ReorderPoint (lines + risk marks)
# -------------------------
plt.figure(figsize=(18, 7))
plt.plot(x, position, "-o", linewidth=2, label="StockPosition (OnHand+OnOrder)")
plt.plot(x, reorder, "-o", linewidth=2, label="ReorderPoint")
if risk.any():
    plt.scatter(x[risk], onhand[risk], marker="x", s=160, label="OnHand < ReorderPoint")
plt.title("Figure 3: StockPosition vs ReorderPoint (All 20 Items)")
plt.xlabel("ItemID")
plt.ylabel("Units")
plt.xticks(x, item, rotation=45, ha="right")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig("fig3_position_vs_reorder.png", dpi=300)
plt.show()

# -------------------------
# FIGURE 4: OnHand Value (bar)
# -------------------------
plt.figure(figsize=(18, 7))
plt.bar(x, onhand_value, label="OnHandValue")
plt.title("Figure 4: OnHand Value (OnHand × UnitCost)")
plt.xlabel("ItemID")
plt.ylabel("Value")
plt.xticks(x, item, rotation=45, ha="right")
plt.grid(True, axis="y")
plt.legend()
plt.tight_layout()
plt.savefig("fig4_onhand_value.png", dpi=300)
plt.show()

print("Saved figures:")
print(" - fig1_onhand_vs_reorder.png")
print(" - fig2_onorder_vs_safety.png")
print(" - fig3_position_vs_reorder.png")
print(" - fig4_onhand_value.png")
