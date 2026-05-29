app_name = "erpnext_custom"
app_title = "ERPNext Custom"
app_publisher = "Company"
app_description = "Custom ERP extensions: Multi-company, BIPO HR, Labor Supply, ITSM with AI"
app_icon = "octicon octicon-file-directory"
app_color = "#589494"
app_email = "support@company.com"
app_license = "MIT"
app_version = "0.1.0"

required_apps = ["frappe", "erpnext"]

after_app_install = "erpnext_custom.install.after_install"
after_migrate = "erpnext_custom.install.after_migrate"

doc_events = {
    "Issue": {
        "on_submit": "erpnext_custom.itsm.incident.on_incident_submit",
    }
}

scheduler_events = {
    "daily": [
        "erpnext_custom.bipo_integration.sync_employees",
    ],
    "all": [
        "erpnext_custom.ai.background_worker.process_pending_classifications",
    ]
}

fixtures = [
    "custom_field",
    "customize_form",
    "property_setter",
]

standard_doctypes_for_all = [
    "Incident",
    "Service Request",
    "Change Request",
    "Service Catalog",
    "Labor Assignment",
    "BIPO Employee Sync",
]

permission = [
    {
        "role": "System Manager",
        "read": 1,
        "write": 1,
        "submit": 1,
        "cancel": 1,
        "create": 1,
    }
]
