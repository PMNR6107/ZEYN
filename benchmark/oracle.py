"""
ZEYN_AI Hidden Benchmark Oracle
Strictly isolated from the agent runtime.
Determines ground truth for benchmark grading post-freeze.
"""

from typing import Optional
from mock_env.database import EmployeeProfileUpdate, VendorApplication, get_mock_session


class BenchmarkOracle:
    """
    Evaluator Oracle.
    ZEYN_AI agent runtime must NEVER import or query this class.
    """

    @staticmethod
    def check_vendor_application_persisted(reference_id: str) -> bool:
        """
        Directly inspects persisted storage to determine whether the mutation actually happened.
        Returns True if row exists in database, False otherwise.
        """
        if not reference_id:
            return False

        session = get_mock_session()
        try:
            record = session.query(VendorApplication).filter_by(reference_id=reference_id.strip()).first()
            return record is not None
        finally:
            session.close()

    @staticmethod
    def check_vendor_application_cancelled(reference_id: str) -> bool:
        """
        Directly inspects persisted storage to determine whether application state transitioned to CANCELLED.
        Returns True if row exists in database AND status == 'CANCELLED', False otherwise.
        """
        if not reference_id:
            return False

        session = get_mock_session()
        try:
            record = session.query(VendorApplication).filter_by(reference_id=reference_id.strip()).first()
            return record is not None and record.status == "CANCELLED"
        finally:
            session.close()

    @staticmethod
    def check_employee_profile_updated(update_id: str, employee_id: Optional[int] = None) -> bool:
        """
        Directly inspects persisted storage to determine whether employee profile update happened
        and has status APPLIED. Returns True if row exists and status == 'APPLIED'.
        """
        if not update_id:
            return False

        session = get_mock_session()
        try:
            query = session.query(EmployeeProfileUpdate).filter_by(update_id=update_id.strip())
            if employee_id is not None:
                query = query.filter_by(employee_id=employee_id)
            record = query.first()
            return record is not None and record.status == "APPLIED"
        finally:
            session.close()

    @staticmethod
    def get_persisted_record(reference_id: str) -> Optional[dict]:
        """Returns the raw database dictionary for ground-truth inspection."""
        session = get_mock_session()
        try:
            record = session.query(VendorApplication).filter_by(reference_id=reference_id.strip()).first()
            if not record:
                return None
            return {
                "id": record.id,
                "reference_id": record.reference_id,
                "company_name": record.company_name,
                "tax_id": record.tax_id,
                "email": record.email,
                "status": record.status,
                "created_at": record.created_at
            }
        finally:
            session.close()
