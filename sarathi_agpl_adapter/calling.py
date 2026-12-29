# SPDX-License-Identifier: AGPL-3.0-only
"""The Calling icon on the home page.

The home page shows only apps that have a page of their own, and Telephony has none: it is used from inside Helpdesk. Customers who
have Calling look for it there, so this app gives it an icon that opens the call log (`add_to_apps_screen` in hooks.py).
"""

import frappe

from sarathi_agpl_adapter.optional_apps import installed

ROLES = {"System Manager", "TP Manager", "TP Agent"}  # those Telephony lets read its call log


def has_app_permission() -> bool:
	"""False as soon as Calling is switched off, although this app may stay for CRM or Raven."""
	return installed("telephony") and bool(ROLES & set(frappe.get_roles()))
