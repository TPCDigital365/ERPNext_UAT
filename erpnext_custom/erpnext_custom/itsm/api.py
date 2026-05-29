import frappe
from frappe import _


@frappe.whitelist(allow_guest=True)
def create_incident(title: str, description: str, category: str = None, priority: str = None, reported_by_email: str = None, **kwargs):
    """Create a new Incident via REST API"""
    try:
        doc = frappe.get_doc({
            "doctype": "Incident",
            "title": title,
            "description": description,
            "category": category,
            "priority": priority or "Medium",
            "status": "New",
            "reported_by_email": reported_by_email,
        })
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        return {"success": True, "incident_id": doc.name, "message": _("Incident created successfully")}
    except Exception as e:
        frappe.log_error(f"Error creating incident via API: {e}", "ITSM API")
        return {"success": False, "error": str(e)}


@frappe.whitelist(allow_guest=True)
def create_service_request(title: str, description: str, service_category: str = None, priority: str = None, **kwargs):
    """Create a new Service Request via REST API"""
    try:
        doc = frappe.get_doc({
            "doctype": "Service Request",
            "title": title,
            "description": description,
            "service_category": service_category,
            "priority": priority or "Medium",
            "status": "New",
        })
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        return {"success": True, "request_id": doc.name, "message": _("Service Request created successfully")}
    except Exception as e:
        frappe.log_error(f"Error creating service request via API: {e}", "ITSM API")
        return {"success": False, "error": str(e)}


@frappe.whitelist()
def get_incident_suggestions(incident_id: str):
    """Return AI suggestions for a given incident"""
    try:
        doc = frappe.get_doc("Incident", incident_id)
        return {
            "success": True,
            "suggestions": doc.ai_suggestions or "",
            "recommended_solution": doc.recommended_solution or "",
            "confidence": doc.ai_confidence or 0,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
