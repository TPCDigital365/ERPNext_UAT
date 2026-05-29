import frappe


def on_incident_submit(doc, method):
    """Triggered when an Incident is submitted — queues async AI processing"""
    if not doc.get("flags", {}).get("skip_ai_processing"):
        frappe.enqueue(
            "erpnext_custom.itsm.incident.process_incident_with_ai",
            doc_name=doc.name,
            queue="default",
            timeout=300,
        )


def process_incident_with_ai(doc_name: str):
    """Classify incident and generate recommendations using AI"""
    try:
        from erpnext_custom.ai.classifier import IncidentClassifier

        doc = frappe.get_doc("Incident", doc_name)
        classifier = IncidentClassifier()

        classification = classifier.classify(
            title=doc.title,
            description=doc.description,
            history_context=_get_history_context(doc),
        )
        if classification:
            doc.update({
                "category": classification.get("category"),
                "priority": classification.get("priority"),
                "impact": classification.get("impact"),
                "ai_confidence": classification.get("confidence"),
            })

        recommendations = classifier.get_recommendations(
            category=doc.category,
            description=doc.description,
        )
        if recommendations:
            doc.ai_suggestions = recommendations.get("suggestions", "")
            doc.recommended_solution = recommendations.get("solution", "")

        doc.flags.skip_ai_processing = True
        doc.save(ignore_permissions=True)

    except Exception as e:
        frappe.log_error(f"Error processing Incident {doc_name} with AI: {e}", "ITSM AI Processing")


def _get_history_context(doc) -> str:
    try:
        rows = frappe.db.sql(
            """SELECT name, title, status FROM `tabIncident`
               WHERE category = %s AND status IN ('Resolved','Closed')
               ORDER BY creation DESC LIMIT 5""",
            (doc.category,),
            as_dict=True,
        )
        if not rows:
            return ""
        return "Recent similar incidents:\n" + "".join(f"- {r.title} ({r.status})\n" for r in rows)
    except Exception:
        return ""
