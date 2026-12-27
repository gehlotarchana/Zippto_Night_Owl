import pandas as pd
import os

# ---------------------------------------------------------
# 0. Setup paths & load raw orders.csv
# ---------------------------------------------------------
DATA_DIR = "data"          # folder containing raw CSVs
OUT_DIR = "clean_data"     # folder where clean CSVs will be saved
os.makedirs(OUT_DIR, exist_ok=True)

orders = pd.read_csv(os.path.join(DATA_DIR, "orders.csv"))
print(f"RAW orders.csv loaded: {len(orders):,} rows")

# ---------------------------------------------------------
# 1. Count raw UTC rows FIRST (Answer for Question 11)
# ---------------------------------------------------------
raw_utc_count = (orders["source_system"] == "legacy_pos").sum()
print(f"\n[Q11] Raw rows stamped in UTC (legacy_pos): {raw_utc_count:,}")

# ---------------------------------------------------------
# 2. Remove duplicate order rows (Answer for Question 10)
# ---------------------------------------------------------
n_before_dup = len(orders)
df = orders.drop_duplicates(subset=["order_id", "status"], keep="first").copy()
dups_removed = n_before_dup - len(df)
print(f"\n[Q10] Duplicates removed on (order_id, status): {dups_removed:,}")
print(f"      Rows remaining: {len(df):,}")

# ---------------------------------------------------------
# 3. Remove internal test orders
# ---------------------------------------------------------
n_before_test = len(df)
df = df[~df["is_test"]].copy()
test_removed = n_before_test - len(df)
print(f"\n[Test] Test orders removed (is_test == True): {test_removed:,}")
print(f"       Rows remaining: {len(df):,}")

# ---------------------------------------------------------
# 4. Standardize city spellings
# ---------------------------------------------------------
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
df["city_clean"] = df["city"].astype(str).str.strip().str.lower().map(city_map)

unmapped = df["city_clean"].isna().sum()
print(f"\n[City] Unmapped city rows: {unmapped}")
print(df["city_clean"].value_counts().to_string())

# ---------------------------------------------------------
# 5. Convert UTC timestamps to IST & create time flags
# ---------------------------------------------------------
is_utc = df["source_system"] == "legacy_pos"
ts_ist = pd.Series(index=df.index, dtype="datetime64[ns]")

# Parse UTC ('Z') -> convert to Asia/Kolkata -> remove timezone label
ts_ist.loc[is_utc] = (
    pd.to_datetime(df.loc[is_utc, "created_at"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

# Parse rows already in IST
ts_ist.loc[~is_utc] = pd.to_datetime(df.loc[~is_utc, "created_at"])

df["created_at_ist"] = ts_ist
df["hour_ist"] = df["created_at_ist"].dt.hour
df["date_ist"] = df["created_at_ist"].dt.date

# Night = 00:00 to 03:59:59 IST
df["is_night"] = df["hour_ist"].between(0, 3)

# Since launch = on or after 28 Sep 2026, 00:00 IST
launch_dt = pd.Timestamp("2026-09-28 00:00:00")
df["since_launch"] = df["created_at_ist"] >= launch_dt

print(f"\n[Time] Date range (IST): {df['created_at_ist'].min()} to {df['created_at_ist'].max()}")

# ---------------------------------------------------------
# 6. Clean & separate REFUNDED rows (strip '-R' suffix)
# ---------------------------------------------------------
refunds = df[df["status"] == "REFUNDED"].copy()
refunds["order_id"] = refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
refunds["refund_amount"] = -refunds["gmv"]  # convert negative GMV to positive

refunds_clean = (
    refunds.groupby("order_id", as_index=False)["refund_amount"]
    .sum()
)
print(f"\n[Refunds] Clean refund rows exported: {len(refunds_clean):,}")

# ---------------------------------------------------------
# 7. Filter DELIVERED orders & export clean CSVs
# ---------------------------------------------------------
cancelled_count = (df["status"] == "CANCELLED").sum()
delivered = df[df["status"] == "DELIVERED"].copy()

# Replace raw city with cleaned city for PostgreSQL simplicity
delivered["city"] = delivered["city_clean"]
delivered = delivered.drop(columns=["city_clean"])

print(f"\n[Cancelled] Cancelled rows excluded: {cancelled_count:,}")
print(f"[Q1] Final DELIVERED orders exported: {len(delivered):,}")

# Verify 100% refund match rate before saving
matched_refunds = delivered["order_id"].isin(refunds_clean["order_id"]).sum()
print(f"[Check] Refunds matched to delivered orders: {matched_refunds:,} / {len(refunds_clean):,}")

# Save clean files
delivered.to_csv(os.path.join(OUT_DIR, "orders_delivered_clean.csv"), index=False)
refunds_clean.to_csv(os.path.join(OUT_DIR, "refunds_clean.csv"), index=False)

print(f"\nDone! Clean CSVs saved to ./{OUT_DIR}/")
