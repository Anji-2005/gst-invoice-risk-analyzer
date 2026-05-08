import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import os


np.random.seed(42)
random.seed(42)


# -----------------------------
# Basic settings
# -----------------------------
NUM_INVOICES = 10000
NUM_VENDORS = 500

DEPARTMENTS = [
    "Finance", "HR", "IT", "Procurement",
    "Operations", "Sales", "Marketing", "Admin"
]

CATEGORIES = [
    "Software", "Hardware", "Travel", "Consulting",
    "Office Supplies", "Legal", "Marketing",
    "Logistics", "Maintenance", "Training"
]

GST_RATES = [0, 5, 12, 18, 28]
PAYMENT_STATUS = ["Paid", "Pending", "Rejected"]
APPROVAL_STATUS = ["Approved", "Pending", "Flagged"]


# -----------------------------
# Helper functions
# -----------------------------
def generate_fake_gstin():
    state_code = random.randint(10, 37)
    pan_part = ''.join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=5))
    number_part = ''.join(random.choices("0123456789", k=4))
    letter_part = random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    entity_code = random.randint(1, 9)
    checksum = random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")

    return f"{state_code}{pan_part}{number_part}{letter_part}{entity_code}Z{checksum}"


def random_date(start_date, end_date):
    days_between = (end_date - start_date).days
    random_days = random.randint(0, days_between)
    return start_date + timedelta(days=random_days)


# -----------------------------
# Create vendors
# -----------------------------
vendors = []

for i in range(1, NUM_VENDORS + 1):
    vendors.append({
        "vendor_id": f"V{i:04d}",
        "vendor_name": f"Vendor_{i:04d}",
        "gstin": generate_fake_gstin()
    })

vendors_df = pd.DataFrame(vendors)


# -----------------------------
# Generate invoice data
# -----------------------------
start_date = datetime(2024, 1, 1)
end_date = datetime(2024, 12, 31)

records = []

for i in range(1, NUM_INVOICES + 1):
    vendor = vendors_df.sample(1).iloc[0]

    invoice_date = random_date(start_date, end_date)
    invoice_amount = round(np.random.lognormal(mean=9, sigma=0.8), 2)

    # Keep values realistic
    invoice_amount = min(invoice_amount, 800000)

    gst_rate = random.choices(
        GST_RATES,
        weights=[5, 10, 15, 60, 10],
        k=1
    )[0]

    gst_amount = round(invoice_amount * gst_rate / 100, 2)
    total_amount = round(invoice_amount + gst_amount, 2)

    payment_status = random.choices(
        PAYMENT_STATUS,
        weights=[75, 20, 5],
        k=1
    )[0]

    if payment_status == "Paid":
        payment_date = invoice_date + timedelta(days=random.randint(1, 90))
    else:
        payment_date = None

    approval_status = random.choices(
        APPROVAL_STATUS,
        weights=[80, 15, 5],
        k=1
    )[0]

    record = {
        "invoice_id": f"INV{i:06d}",
        "vendor_id": vendor["vendor_id"],
        "vendor_name": vendor["vendor_name"],
        "invoice_date": invoice_date.date(),
        "department": random.choice(DEPARTMENTS),
        "invoice_category": random.choice(CATEGORIES),
        "invoice_amount": invoice_amount,
        "gst_rate": gst_rate,
        "gst_amount": gst_amount,
        "total_amount": total_amount,
        "gstin": vendor["gstin"],
        "payment_status": payment_status,
        "approval_status": approval_status,
        "payment_date": payment_date.date() if payment_date else None
    }

    records.append(record)

df = pd.DataFrame(records)


# -----------------------------
# Inject realistic risk cases
# -----------------------------

# 1. GST mismatch: around 3%
gst_mismatch_indices = df.sample(frac=0.03, random_state=42).index
df.loc[gst_mismatch_indices, "gst_amount"] = (
    df.loc[gst_mismatch_indices, "gst_amount"] *
    np.random.uniform(0.7, 1.4, size=len(gst_mismatch_indices))
).round(2)
df.loc[gst_mismatch_indices, "total_amount"] = (
    df.loc[gst_mismatch_indices, "invoice_amount"] +
    df.loc[gst_mismatch_indices, "gst_amount"]
).round(2)


# 2. Missing GSTIN: around 4%
missing_gstin_indices = df.sample(frac=0.04, random_state=43).index
df.loc[missing_gstin_indices, "gstin"] = None


# 3. Round-number invoice amounts: around 5%
round_amount_indices = df.sample(frac=0.05, random_state=44).index
round_values = [10000, 25000, 50000, 100000, 250000, 500000]

df.loc[round_amount_indices, "invoice_amount"] = np.random.choice(
    round_values,
    size=len(round_amount_indices)
)

df.loc[round_amount_indices, "gst_amount"] = (
    df.loc[round_amount_indices, "invoice_amount"] *
    df.loc[round_amount_indices, "gst_rate"] / 100
).round(2)

df.loc[round_amount_indices, "total_amount"] = (
    df.loc[round_amount_indices, "invoice_amount"] +
    df.loc[round_amount_indices, "gst_amount"]
).round(2)


# 4. Vendor cost spike: around 3%
spike_indices = df.sample(frac=0.03, random_state=45).index
df.loc[spike_indices, "invoice_amount"] = (
    df.loc[spike_indices, "invoice_amount"] *
    np.random.uniform(3, 8, size=len(spike_indices))
).round(2)

df.loc[spike_indices, "gst_amount"] = (
    df.loc[spike_indices, "invoice_amount"] *
    df.loc[spike_indices, "gst_rate"] / 100
).round(2)

df.loc[spike_indices, "total_amount"] = (
    df.loc[spike_indices, "invoice_amount"] +
    df.loc[spike_indices, "gst_amount"]
).round(2)


# 5. Duplicate invoices: around 2%
duplicate_sample = df.sample(frac=0.02, random_state=46).copy()

duplicate_sample["invoice_id"] = [
    f"INV_DUP_{i:06d}" for i in range(1, len(duplicate_sample) + 1)
]

df = pd.concat([df, duplicate_sample], ignore_index=True)


# -----------------------------
# Save dataset
# -----------------------------
output_path = "data/raw/synthetic_invoices.csv"

os.makedirs("data/raw", exist_ok=True)
df.to_csv(output_path, index=False)

print("Synthetic invoice dataset created successfully.")
print(f"Rows created: {len(df)}")
print(f"File saved at: {output_path}")