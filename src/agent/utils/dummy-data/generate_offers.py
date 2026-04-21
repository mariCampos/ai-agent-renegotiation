import pandas as pd
from datetime import datetime, timedelta
import random
import uuid
import os

# Number of installments available
INSTALLMENTS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 18, 20, 24, 25, 30, 36, 48, 60]

# Set the base directory to where the script is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Load the provided base CSV into a DataFrame
base_debts_path = os.path.join(BASE_DIR, "dummy-debts.csv")
base_debts = pd.read_csv(base_debts_path)

all_offers = []

# Generate offers for each debt
for _, row in base_debts.iterrows():
    debt_id = row["id"]
    customer_id = row["customer_id"]
    total_value = row["outstanding_balance"]

    for num_installments in INSTALLMENTS:
        discount = max(0.25 - (num_installments / 60) * 0.24, 0.01)
        downpayment = total_value * random.uniform(0.05, 0.10)

        if num_installments == 1:
            amount_to_pay = total_value * (1 - discount)
            offer = {
                "offer_id": str(uuid.uuid4()),
                "debt_id": debt_id,
                "customer_id": customer_id,
                "num_installments": 1,
                "installment_value": 0.0,
                "downpayment": round(amount_to_pay, 2),
                "due_date": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
                "outstanding_balance": round(total_value * (1 - discount), 2),
                "type": "single-payment"
            }

        else:
            financed_amount = (total_value - downpayment) * (1 - discount)
            installment_value = financed_amount / num_installments
            offer = {
                "offer_id": str(uuid.uuid4()),
                "debt_id": debt_id,
                "customer_id": customer_id,
                "num_installments": num_installments,
                "installment_value": round(installment_value, 2),
                "downpayment": round(downpayment, 2),
                "due_date": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
                "outstanding_balance": round(downpayment + financed_amount, 2),
                "type": "financing"
            }

        all_offers.append(offer)

# Save all offers to a single CSV file
csv_path = os.path.join(BASE_DIR, "dummy-offers.csv")
df_offers = pd.DataFrame(all_offers)
df_offers.to_csv(csv_path, index=False)

print(f"Generated CSV for {len(base_debts)} debts as '{csv_path}'.")
