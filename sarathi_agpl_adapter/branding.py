# SPDX-License-Identifier: AGPL-3.0-only
"""Branding of the optional apps (story P5-13): the brand name each app shows, set on its own settings document.

Only for an app that is installed, and only if its settings DocType really has the field. Anything else is skipped and
reported, never guessed at, so a field renamed upstream shows up as a "skipped" line and a failing check rather than an error
on install. Safe to run again: a value already in place is left alone.
"""

import frappe

from sarathi_agpl_adapter.optional_apps import APPS, installed


def apply() -> dict[str, str]:
	"""Set the brand names. Returns {app: "set" | "unchanged" | "has no brand setting" | "skipped: <why>"}."""
	result = {}
	for name, app in APPS.items():
		if not installed(name):
			result[name] = "skipped: app not installed"
			continue
		if not app.branding_doctype:
			result[name] = "has no brand setting"
			continue
		if not frappe.db.exists("DocType", app.branding_doctype):
			result[name] = f"skipped: no {app.branding_doctype} DocType"
			continue
		if not frappe.get_meta(app.branding_doctype).has_field(app.branding_field):
			result[name] = f"skipped: {app.branding_doctype} has no field {app.branding_field}"
			continue
		current = frappe.db.get_single_value(app.branding_doctype, app.branding_field)
		if current == app.brand_name:
			result[name] = "unchanged"
			continue
		frappe.db.set_single_value(app.branding_doctype, app.branding_field, app.brand_name)
		result[name] = "set"
	return result


def verify() -> None:
	"""Fail loudly if an installed optional app does not show its Sarathi brand name (run after install, like the GPL adapter's)."""
	wrong = []
	for name, state in apply().items():
		if state.startswith("skipped: ") and "not installed" not in state:
			wrong.append(f"{name}: {state}")
	if wrong:
		frappe.throw("; ".join(wrong))
