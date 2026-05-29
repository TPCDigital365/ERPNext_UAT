import requests
import frappe
from datetime import datetime, timedelta
from typing import Dict, List


class BIPOConnector:
    """Connector for BIPO Cloud API"""

    def __init__(self):
        self.settings = frappe.get_cached_doc("BIPO Settings")
        self.base_url = self.settings.bipo_base_url or "https://ap9.bipocloud.com"
        self.client_id = self.settings.bipo_client_id
        self.client_secret = self.settings.bipo_client_secret
        self.tenant_id = self.settings.bipo_tenant_id
        self.auth_token = None
        self.token_expiry = None

    def authenticate(self) -> bool:
        try:
            response = requests.post(
                f"{self.base_url}/oauth/token",
                json={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "grant_type": "client_credentials",
                    "scope": "IMC",
                },
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            self.auth_token = data.get("access_token")
            expires_in = data.get("expires_in", 3600)
            self.token_expiry = datetime.now() + timedelta(seconds=expires_in * 0.9)
            return bool(self.auth_token)
        except Exception as e:
            frappe.log_error(f"BIPO Authentication Error: {e}", "BIPO Integration")
            return False

    def is_token_valid(self) -> bool:
        return bool(self.auth_token and self.token_expiry and datetime.now() < self.token_expiry)

    def get_employees(self, date_from: str = None, date_to: str = None) -> List[Dict]:
        if not self.is_token_valid():
            if not self.authenticate():
                raise Exception("Failed to authenticate with BIPO")

        try:
            if not date_from:
                date_from = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
            if not date_to:
                date_to = (datetime.now() + timedelta(days=365 * 10)).strftime("%Y-%m-%d")

            response = requests.post(
                f"{self.base_url}/IMC/api2/BIPOExport/GetView",
                json={"ViewName": "BIPO-AZURE-EMP", "DateJoin": date_from, "UpdateOnFrom": date_from, "UpdateOnTo": date_to},
                headers={"Authorization": f"Bearer {self.auth_token}", "Content-Type": "application/json"},
                timeout=60,
            )
            response.raise_for_status()
            return response.json().get("data", [])
        except Exception as e:
            frappe.log_error(f"BIPO Get Employees Error: {e}", "BIPO Integration")
            return []


def sync_employees():
    """Scheduled daily job: sync employees from BIPO to ERPNext"""
    try:
        frappe.logger().info("Starting BIPO employee sync...")
        connector = BIPOConnector()
        bipo_employees = connector.get_employees()

        if not bipo_employees:
            frappe.logger().warning("No employees returned from BIPO")
            return

        sync_count = sum(1 for emp in bipo_employees if sync_bipo_employee(emp))
        frappe.logger().info(f"BIPO sync completed: {sync_count}/{len(bipo_employees)} employees synced")

        frappe.get_doc({
            "doctype": "BIPO Sync Log",
            "sync_date": datetime.now(),
            "employees_synced": sync_count,
            "total_employees": len(bipo_employees),
            "status": "Success",
        }).insert(ignore_permissions=True)
        frappe.db.commit()

    except Exception as e:
        frappe.log_error(f"BIPO Sync Error: {e}", "BIPO Integration")
        frappe.get_doc({
            "doctype": "BIPO Sync Log",
            "sync_date": datetime.now(),
            "status": "Error",
            "error_message": str(e),
        }).insert(ignore_permissions=True)
        frappe.db.commit()


def sync_bipo_employee(bipo_data: Dict) -> bool:
    try:
        bipo_emp_id = bipo_data.get("EmployeeID")
        if not bipo_emp_id:
            return False

        existing = frappe.db.exists("Employee", {"bipo_employee_id": bipo_emp_id})
        emp_doc = frappe.get_doc("Employee", existing) if existing else frappe.new_doc("Employee")

        emp_doc.update({
            "bipo_employee_id": bipo_emp_id,
            "first_name": bipo_data.get("FirstName", ""),
            "last_name": bipo_data.get("LastName", ""),
            "employee_name": f"{bipo_data.get('FirstName', '')} {bipo_data.get('LastName', '')}".strip(),
            "company_email": bipo_data.get("Email", ""),
            "status": "Active" if bipo_data.get("EmployeeStatus") == "Active" else "Left",
            "date_of_joining": bipo_data.get("DateOfJoining"),
            "company": bipo_data.get("CompanyCode"),
        })

        if existing:
            emp_doc.save(ignore_permissions=True)
        else:
            emp_doc.insert(ignore_permissions=True)
        return True

    except Exception as e:
        frappe.log_error(f"Error syncing employee {bipo_data.get('EmployeeID')}: {e}", "BIPO Integration")
        return False
