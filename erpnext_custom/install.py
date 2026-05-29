import frappe
from frappe.core.doctype.property_setter.property_setter import make_property_setter


def after_install():
    """Setup custom configurations after app installation"""
    pass


def after_migrate():
    """Run migrations and updates after frappe migrate"""
    frappe.db.commit()
