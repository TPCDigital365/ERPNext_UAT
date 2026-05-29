import frappe


def process_pending_classifications():
    """Scheduler job: process Incidents that have not yet been classified by AI"""
    pending = frappe.get_all(
        "Incident",
        filters={"docstatus": 1, "ai_confidence": 0, "category": ("is", "not set")},
        fields=["name"],
        limit=10,
    )
    for row in pending:
        try:
            frappe.enqueue(
                "erpnext_custom.itsm.incident.process_incident_with_ai",
                doc_name=row.name,
                queue="default",
                timeout=300,
            )
        except Exception as e:
            frappe.log_error(f"Error queuing AI classification for {row.name}: {e}", "AI Background Worker")
