% -------------------------
% 1) Load data
% -------------------------
INPUT_CSV = "supply_dataset_20_items.csv";
T = readtable(INPUT_CSV);
T = sortrows(T, "ItemID");

itemID  = string(T.ItemID);
X = 1:length(itemID);

onHand  = T.OnHand;
onOrder = T.OnOrder;
reorder = T.ReorderPoint;
safety  = T.SafetyStock;
unitCost = T.UnitCost;

position = onHand + onOrder;
onHandValue = onHand .* unitCost;

risk = onHand < reorder;

% -------------------------
% FIGURE 1: OnHand vs ReorderPoint
% -------------------------
figure(1); clf;
set(gcf,"Position",[80 80 1400 550]);
bar(X, [onHand reorder], "grouped");
title("Figure 1: OnHand vs ReorderPoint (All 20 Items)");
xlabel("ItemID"); ylabel("Units");
legend("OnHand","ReorderPoint","Location","best");
grid on;
xticks(X); xticklabels(itemID); xtickangle(45);
exportgraphics(gcf, "fig1_onhand_vs_reorder.png", "Resolution", 300);

% -------------------------
% FIGURE 2: OnOrder vs SafetyStock
% -------------------------
figure(2); clf;
set(gcf,"Position",[80 80 1400 550]);
bar(X, [onOrder safety], "grouped");
title("Figure 2: OnOrder vs SafetyStock (All 20 Items)");
xlabel("ItemID"); ylabel("Units");
legend("OnOrder","SafetyStock","Location","best");
grid on;
xticks(X); xticklabels(itemID); xtickangle(45);
exportgraphics(gcf, "fig2_onorder_vs_safety.png", "Resolution", 300);

% -------------------------
% FIGURE 3: StockPosition vs ReorderPoint + risk markers
% -------------------------
figure(3); clf;
set(gcf,"Position",[80 80 1400 550]);
plot(X, position, "-o", "LineWidth", 2); hold on;
plot(X, reorder, "-o", "LineWidth", 2);
plot(X(risk), onHand(risk), "x", "MarkerSize", 10, "LineWidth", 2);
title("Figure 3: StockPosition vs ReorderPoint (All 20 Items)");
xlabel("ItemID"); ylabel("Units");
legend("StockPosition","ReorderPoint","OnHand < ReorderPoint","Location","best");
grid on;
xticks(X); xticklabels(itemID); xtickangle(45);
hold off;
exportgraphics(gcf, "fig3_position_vs_reorder.png", "Resolution", 300);

% -------------------------
% FIGURE 4: OnHand Value
% -------------------------
figure(4); clf;
set(gcf,"Position",[80 80 1400 550]);
bar(X, onHandValue);
title("Figure 4: OnHand Value (OnHand × UnitCost)");
xlabel("ItemID"); ylabel("Value");
grid on;
xticks(X); xticklabels(itemID); xtickangle(45);
exportgraphics(gcf, "fig4_onhand_value.png", "Resolution", 300);

disp("Saved figures:")
disp(" - fig1_onhand_vs_reorder.png")
disp(" - fig2_onorder_vs_safety.png")
disp(" - fig3_position_vs_reorder.png")
disp(" - fig4_onhand_value.png")
