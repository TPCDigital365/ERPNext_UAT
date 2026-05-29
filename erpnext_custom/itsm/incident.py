"""
ITSM Module - Incident Management

Core incident handling with AI-powered classification, priority assessment, and automation.
"""

import frappe
from frappe import _
from typing import Dict, Optional


def on_incident_submit(doc, method):
    """
    Called when incident is submitted
    Triggers AI classification and suggestion engine
    """
    if not doc.get("flags", {}).get("skip_ai_processing"):
        # Queue AI processing as async task
        frappe.enqueue(
            process_incident_with_ai,
            doc_name=doc.name,
            queue="default",
            timeout=300
        )


def process_incident_with_ai(doc_name: str):
    """
    Process incident with AI:
    1. Auto-classify (category, priority, impact)
    2. Generate recommendations
    3. Auto-route if applicable
    """
    try:
        from .ai.classifier import IncidentClassifier
        
        doc = frappe.get_doc("Incident", doc_name)
        
        classifier = IncidentClassifier()
        
        # 1. Classify incident
        classification = classifier.classify(
            description=doc.description,
            title=doc.title,
            history_context=get_incident_history_context(doc)
        )
        
        if classification:
            doc.update({
                "category": classification.get("category"),
                "priority": classification.get("priority"),
                "impact": classification.get("impact"),
                "ai_confidence": classification.get("confidence"),
            })
        
        # 2. Get recommendations
        recommendations = classifier.get_recommendations(
            category=doc.category,
            description=doc.description
        )
        
        if recommendations:
            doc.ai_suggestions = recommendations.get("suggestions", "")
            doc.recommended_solution = recommendations.get("solution", "")
        
        doc.flags.skip_ai_processing = True
        doc.save()
        
    except Exception as e:
        frappe.log_error(f"Error processing incident {doc_name} with AI: {str(e)}", "ITSM AI Processing")


def get_incident_history_context(doc) -> str:
    """Get relevant incident history for context"""
    try:
        similar_incidents = frappe.db.sql("""
            SELECT name, title, category, status
            FROM `tabIncident`
            WHERE category = %s AND status IN ('Resolved', 'Closed')
            ORDER BY creation DESC
            LIMIT 5
        """, (doc.category,), as_dict=True)
        
        context = ""
        if similar_incidents:
            context = "Recent similar incidents:\n"
            for inc in similar_incidents:
                context += f"- {inc.title} ({inc.status})\n"
        
        return context
    except:
        return ""


class IncidentStatus:
    """Incident status constants"""
    NEW = "New"
    ASSIGNED = "Assigned"
    IN_PROGRESS = "In Progress"
    RESOLVED = "Resolved"
    CLOSED = "Closed"
    CANCELLED = "Cancelled"


class IncidentPriority:
    """Incident priority constants"""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class IncidentImpact:
    """Incident impact on business"""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
