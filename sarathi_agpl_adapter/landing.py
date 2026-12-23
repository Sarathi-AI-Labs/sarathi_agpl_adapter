# SPDX-License-Identifier: AGPL-3.0-only
"""Where people land after login on a site with Helpdesk (story P8-03).

Helpdesk's installer makes /helpdesk the portal's home page. Frappe also uses that value for people of the company who have no
page of their own, so on a site with the whole ERP everybody started in Helpdesk. Two settings put them back on the ERP desk:
the site's default app, and for Administrator, who holds every role and with it the one Helpdesk gives its customers, a default
workspace. Helpdesk's customers get their page from that role and still start in Helpdesk.

A choice already made is kept, and every user can still choose a default app. Safe to run again.
"""

import frappe

from sarathi_agpl_adapter.optional_apps import installed

DEFAULT_APP, WORKSPACE = "erpnext", "Home"


def apply() -> None:
	if not installed("helpdesk"):
		return
	if not frappe.db.get_single_value("System Settings", "default_app"):
		frappe.db.set_single_value("System Settings", "default_app", DEFAULT_APP)
	if not frappe.db.get_value("User", "Administrator", "default_workspace") and frappe.db.exists(
		"Workspace", WORKSPACE
	):
		frappe.db.set_value("User", "Administrator", "default_workspace", WORKSPACE)
