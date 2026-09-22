"""
Audit 3: Database row reconciliation in PostgreSQL (zeyn_mock)
Inspects all rows in vendor_applications, their status, reference IDs, and creation times.
"""
import sys
import os
sys.path.insert(0, os.path.abspath("."))
from mock_env.database import get_mock_session, VendorApplication

session = get_mock_session()
apps = session.query(VendorApplication).order_by(VendorApplication.id).all()

print(f"Total rows in vendor_applications: {len(apps)}")

reg_apps = [a for a in apps if not a.reference_id.startswith("VND-2026-C")]
cancel_apps = [a for a in apps if a.reference_id.startswith("VND-2026-C")]

print(f"Registration rows (inserted by registration workflow): {len(reg_apps)}")
print(f"Cancellation rows (pre-seeded for cancellation workflow): {len(cancel_apps)}")

# Status breakdown
status_counts = {}
for a in apps:
    status_counts[a.status] = status_counts.get(a.status, 0) + 1
print(f"\nOverall status distribution: {status_counts}")

cancel_status = {}
for a in cancel_apps:
    cancel_status[a.status] = cancel_status.get(a.status, 0) + 1
print(f"Cancellation rows status distribution: {cancel_status}")

reg_status = {}
for a in reg_apps:
    reg_status[a.status] = reg_status.get(a.status, 0) + 1
print(f"Registration rows status distribution: {reg_status}")

print("\n--- SAMPLE CANCELLATION ROWS ---")
for a in cancel_apps[:10]:
    print(f"  {a.reference_id} | {a.status} | {a.company_name} | {a.created_at}")

print("\n--- SAMPLE REGISTRATION ROWS ---")
for a in reg_apps[:10]:
    print(f"  {a.reference_id} | {a.status} | {a.company_name} | {a.created_at}")
