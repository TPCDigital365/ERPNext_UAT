"""
ITSM REST API Endpoints

Exposes Incident, Service Request, and Change Request creation via REST API
"""

import frappe
from frappe import _
import json


@frappe.whitelist(allow_guest=True)
def create_incident(
    title: str,
    description: str,
    category: str = None,
    priority: str = None,
    reported_by_email: str = None,
    **kwargs
):
    """
    Create a new incident via API
    
    Args:
        title: Incident title
        description: Incident description
        category: Incident category
        priority: Priority level (Critical, High, Medium, Low)
        reported_by_email: Email of person reporting
    
    Returns:
        Incident document
    """
    try:
        incident = frappe.get_doc({
            "doctype": "Incident",
            "title": title,
            "description": description,
            "category": category,
            "priority": priority or "Medium",
            "status": "New",
        })
        
        if reported_by_email:
            incident.reported_by_email = reported_by_email
        
        incident.insert()
        frappe.db.commit()
        
        return {
            "success": True,
            "incident_id": incident.name,
            "message": _("Incident created successfully")
        }
        
    except Exception as e:
        frappe.log_error(f"Error creating incident via API: {str(e)}", "ITSM API")
        return {
            "success": False,
            "error": str(e)
        }


@frappe.whitelist(allow_guest=True)
def create_service_request(
    title: str,
    description: str,
    service_category: str = None,
    priority: str = None,
    **kwargs
):
    """
    Create a new service request via API
    
    Args:
        title: Request title
        description: Request description
        service_category: Category of service
        priority: Priority level
    
    Returns:
        Service Request document
    """
    try:
        sr = frappe.get_doc({
            "doctype": "Service Request",
            "title": title,
            "description": description,
            "service_category": service_category,
            "priority": priority or "Medium",
            "status": "New",
        })
        
        sr.insert()
        frappe.db.commit()
        
        return {
            "success": True,
            "request_id": sr.name,
            "message": _("Service Request created successfully")
        }
        
    except Exception as e:
        frappe.log_error(f"Error creating service request via API: {str(e)}", "ITSM API")
        return {
            "success": False,
            "error": str(e)
        }


@frappe.whitelist()
def get_incident_suggestions(incident_id: str):
    """
    Get AI suggestions for an incident
    
    Args:
        incident_id: Name of the incident
    
    Returns:
        Suggestions from AI
    """
    try:
        incident = frappe.get_doc("Incident", incident_id)
        
        return {
            "success": True,
            "suggestions": incident.ai_suggestions or "No suggestions available",
            "recommended_solution": incident.recommended_solution or "No solution recommended",
            "confidence": incident.ai_confidence or 0,
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
