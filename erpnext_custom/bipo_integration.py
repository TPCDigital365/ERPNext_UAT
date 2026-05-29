"""
BIPO Employee Synchronization Module

Handles integration with BIPO HR system to sync employee data.
Pulls employee information and keeps ERPNext employee records in sync.
"""

import json
import requests
import frappe
from frappe import _
from datetime import datetime, timedelta
from typing import Dict, List, Optional


class BIPOConnector:
    """Connector for BIPO Cloud API"""
    
    def __init__(self):
        """Initialize BIPO connector with credentials from settings"""
        self.settings = frappe.get_cached_doc("BIPO Settings")
        self.base_url = self.settings.bipo_base_url or "https://ap9.bipocloud.com"
        self.client_id = self.settings.bipo_client_id
        self.client_secret = self.settings.bipo_client_secret
        self.tenant_id = self.settings.bipo_tenant_id
        self.auth_token = None
        self.token_expiry = None
        
    def authenticate(self) -> bool:
        """Get OAuth2 token from BIPO"""
        try:
            auth_url = f"{self.base_url}/oauth/token"
            auth_body = {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "grant_type": "client_credentials",
                "scope": "IMC",
            }
            
            response = requests.post(auth_url, json=auth_body, timeout=30)
            response.raise_for_status()
            
            auth_response = response.json()
            self.auth_token = auth_response.get("access_token")
            
            # Token expiry in seconds (default 3600, use 90% of that)
            expires_in = auth_response.get("expires_in", 3600)
            self.token_expiry = datetime.now() + timedelta(seconds=expires_in * 0.9)
            
            return bool(self.auth_token)
            
        except Exception as e:
            frappe.log_error(f"BIPO Authentication Error: {str(e)}", "BIPO Integration")
            return False
    
    def is_token_valid(self) -> bool:
        """Check if current token is still valid"""
        return self.auth_token and self.token_expiry and datetime.now() < self.token_expiry
    
    def get_employees(self, date_from: str = None, date_to: str = None) -> List[Dict]:
        """
        Get employees from BIPO
        
        Args:
            date_from: Start date for employee data (YYYY-MM-DD)
            date_to: End date for employee data (YYYY-MM-DD)
            
        Returns:
            List of employee dictionaries
        """
        if not self.is_token_valid():
            if not self.authenticate():
                raise Exception("Failed to authenticate with BIPO")
        
        try:
            if not date_from:
                date_from = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
            if not date_to:
                date_to = (datetime.now() + timedelta(days=365*10)).strftime("%Y-%m-%d")
            
            url = f"{self.base_url}/IMC/api2/BIPOExport/GetView"
            headers = {
                "Authorization": f"Bearer {self.auth_token}",
                "Content-Type": "application/json"
            }
            
            body = {
                "ViewName": "BIPO-AZURE-EMP",  # Adjust based on actual BIPO view
                "DateJoin": date_from,
                "UpdateOnFrom": date_from,
                "UpdateOnTo": date_to,
            }
            
            response = requests.post(url, json=body, headers=headers, timeout=60)
            response.raise_for_status()
            
            return response.json().get("data", [])
            
        except Exception as e:
            frappe.log_error(f"BIPO Get Employees Error: {str(e)}", "BIPO Integration")
            return []


def sync_employees():
    """
    Scheduled job to sync employees from BIPO to ERPNext
    Runs daily to pull new/updated employee records
    """
    try:
        frappe.logger().info("Starting BIPO employee sync...")
        
        connector = BIPOConnector()
        bipo_employees = connector.get_employees()
        
        if not bipo_employees:
            frappe.logger().warning("No employees returned from BIPO")
            return
        
        sync_count = 0
        for bipo_emp in bipo_employees:
            if sync_bipo_employee(bipo_emp):
                sync_count += 1
        
        frappe.logger().info(f"BIPO sync completed: {sync_count} employees synced")
        
        # Log sync activity
        frappe.get_doc({
            "doctype": "BIPO Sync Log",
            "sync_date": datetime.now(),
            "employees_synced": sync_count,
            "total_employees": len(bipo_employees),
            "status": "Success"
        }).insert()
        frappe.db.commit()
        
    except Exception as e:
        frappe.log_error(f"BIPO Sync Error: {str(e)}", "BIPO Integration")
        frappe.get_doc({
            "doctype": "BIPO Sync Log",
            "sync_date": datetime.now(),
            "status": "Error",
            "error_message": str(e)
        }).insert()
        frappe.db.commit()


def sync_bipo_employee(bipo_data: Dict) -> bool:
    """
    Sync single BIPO employee to ERPNext
    
    Args:
        bipo_data: Employee data from BIPO
        
    Returns:
        True if sync successful, False otherwise
    """
    try:
        bipo_emp_id = bipo_data.get("EmployeeID")
        if not bipo_emp_id:
            return False
        
        # Check if employee already exists
        existing = frappe.db.exists("Employee", {"bipo_employee_id": bipo_emp_id})
        
        emp_doc = frappe.get_doc("Employee", existing) if existing else frappe.new_doc("Employee")
        
        # Map BIPO fields to ERPNext Employee
        emp_doc.update({
            "bipo_employee_id": bipo_emp_id,
            "first_name": bipo_data.get("FirstName", ""),
            "last_name": bipo_data.get("LastName", ""),
            "employee_name": f"{bipo_data.get('FirstName', '')} {bipo_data.get('LastName', '')}".strip(),
            "email": bipo_data.get("Email", ""),
            "status": "Active" if bipo_data.get("EmployeeStatus") == "Active" else "Inactive",
            "date_of_joining": bipo_data.get("DateOfJoining"),
            "company": bipo_data.get("CompanyCode"),  # Adjust field mapping as needed
        })
        
        emp_doc.save()
        return True
        
    except Exception as e:
        frappe.log_error(f"Error syncing employee {bipo_data.get('EmployeeID')}: {str(e)}", "BIPO Integration")
        return False
