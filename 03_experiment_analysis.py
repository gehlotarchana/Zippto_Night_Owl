import pandas as pd
import numpy as np
from scipy import stats
import json
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# 1. Load cleaned orders, experiment, customers & costs
# ---------------------------------------------------------
orders = pd.read_csv("clean_data/orders_delivered_clean.csv")
exp = pd.read_csv("data/experiment_assignment.csv")
customers = pd.read_csv("data/customers.csv")
cost_rider = pd.read_csv("data/cost_rider_by_hour.csv")
with open("data/cost_sheet.json") as f:
    cost_sheet = json.load(f)

orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])
launch_dt = pd.Timestamp("2026-09-28 00:00:00")

# Filter to delivered night orders since launch
night = orders[(orders["since_launch"]) & (orders["is_night"])].copy()
night = night.merge(cost_rider, left_on="hour_ist", right_on="hour", how="left")

# Variable contribution margin per order (before fixed store cost)
gm_rate = cost_sheet["gross_margin_on_goods"]
pkg_cost = cost_sheet["packaging_cost_per_order"]
night["net_revenue"] = gm_rate * (night["gmv"] - night["discount"]) + night["delivery_fee"]
night["variable_cm"] = night["net_revenue"] - night["rider_cost_per_order"] - pkg_cost

# Week number since launch (1 to 8)
night["week"] = ((night["created_at_ist"] - launch_dt).dt.days // 7) + 1

# ---------------------------------------------------------
# 2. SRM Check (Is the 50/50 split truly random?)
# ---------------------------------------------------------
group_counts = exp["experiment_group"].value_counts()
n_treat = group_counts["free_delivery"]
n_ctrl = group_counts["control"]

chi2_srm, p_srm = stats.chisquare([n_treat, n_ctrl], [len(exp) / 2, len(exp) / 2])
print("=== 1. SRM CHECK (50/50) ===")
print(f"free_delivery: {n_treat:,} | control: {n_ctrl:,} | Chi2 = {chi2_srm:.4f}, p = {p_srm:.4f}")

# Check balance across cities
exp_city = exp.merge(customers[["customer_id", "city"]], on="customer_id", how="left")
ct_city = pd.crosstab(exp_city["city"], exp_city["experiment_group"])
chi2_city, p_city, _, _ = stats.chi2_contingency(ct_city)
print(f"City balance Chi2 = {chi2_city:.4f}, p = {p_city:.4f}\n")

# ---------------------------------------------------------
# 3. Metric Comparisons (p-values & 95% Confidence Intervals)
# ---------------------------------------------------------
user_agg = night.groupby("customer_id", as_index=False).agg(
    night_orders=("order_id", "count"),
    total_var_cm=("variable_cm", "sum"),
)
users = exp[["customer_id", "experiment_group"]].merge(user_agg, on="customer_id", how="left")
users["night_orders"] = users["night_orders"].fillna(0)
users["total_var_cm"] = users["total_var_cm"].fillna(0.0)
users["converted"] = (users["night_orders"] > 0).astype(int)

t_df = users[users["experiment_group"] == "free_delivery"]
c_df = users[users["experiment_group"] == "control"]

def compare_means(col, label):
    t_vals, c_vals = t_df[col], c_df[col]
    diff = t_vals.mean() - c_vals.mean()
    se = np.sqrt(t_vals.var(ddof=1) / len(t_vals) + c_vals.var(ddof=1) / len(c_vals))
    t_stat, p_val = stats.ttest_ind(t_vals, c_vals, equal_var=False)
    lift = (diff / c_vals.mean()) * 100
    print(f"{label}:")
    print(f"  free_delivery: {t_vals.mean():.4f} | control: {c_vals.mean():.4f}")
    print(f"  diff: {diff:+.4f} ({lift:+.2f}%) | 95% CI: [{diff - 1.96*se:+.4f}, {diff + 1.96*se:+.4f}] | p = {p_val:.4e}\n")

print("=== 2. METRIC COMPARISONS ===")
compare_means("converted", "Conversion Rate (placed >=1 night order)")
compare_means("night_orders", "Frequency (night orders / assigned user)")
compare_means("total_var_cm", "Variable Contribution Margin / assigned user (INR)")

# Order-level AOV
night_exp = night.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
t_aov = night_exp[night_exp["experiment_group"] == "free_delivery"]["gmv"]
c_aov = night_exp[night_exp["experiment_group"] == "control"]["gmv"]
diff_aov = t_aov.mean() - c_aov.mean()
se_aov = np.sqrt(t_aov.var(ddof=1) / len(t_aov) + c_aov.var(ddof=1) / len(c_aov))
_, p_aov = stats.ttest_ind(t_aov, c_aov, equal_var=False)
print("AOV (GMV per night order):")
print(f"  free_delivery: {t_aov.mean():.2f} | control: {c_aov.mean():.2f}")
print(f"  diff: {diff_aov:+.2f} ({diff_aov/c_aov.mean()*100:+.2f}%) | 95% CI: [{diff_aov-1.96*se_aov:+.2f}, {diff_aov+1.96*se_aov:+.2f}] | p = {p_aov:.4e}\n")

# ---------------------------------------------------------
# 4. Novelty Effect Check (Weekly % Lift)
# ---------------------------------------------------------
wk = night_exp.groupby(["week", "experiment_group"])["order_id"].count().unstack(fill_value=0)
wk["treat_per_user"] = wk["free_delivery"] / n_treat
wk["ctrl_per_user"] = wk["control"] / n_ctrl
wk["lift_pct"] = ((wk["treat_per_user"] - wk["ctrl_per_user"]) / wk["ctrl_per_user"]) * 100
print("=== 3. WEEKLY LIFT (NOVELTY CHECK) ===")
print(wk[["free_delivery", "control", "lift_pct"]].round(2))

# Save chart for your report / GitHub repo
plt.figure(figsize=(8, 4.5))
plt.plot(wk.index, wk["lift_pct"], marker="o", linewidth=2, color="#2563eb")
plt.axhline(0, color="gray", linestyle="--", linewidth=1)
plt.title("Free Delivery Experiment: Weekly % Lift in Night Orders per User")
plt.xlabel("Week Since Launch (Week 1 = 28 Sep 2026)")
plt.ylabel("% Lift vs. Control")
plt.xticks(wk.index)
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig("m4_weekly_lift.png", dpi=150)
print("\nSaved chart: m4_weekly_lift.png")
