# SPDX-License-Identifier: AGPL-3.0-only
"""Raven for everybody it is meant for (P8-24).

Raven shows its icon only to people with a Raven User record. With its setting "Automatically add system users to Raven" on, the
default, it makes that record when a User is saved, which leaves two gaps:

- people who were on the site before Raven was installed have no icon until somebody saves their User;
- the role is added after the User was written, so it is lost: the icon is there, but Raven opens nothing, and the next save of
  that User switches their Raven off.

`apply` closes both for the people of today, `add_role` for everyone saved later. Somebody whose access was taken away (their
Raven User is disabled) does not get it back, and with the setting off nothing happens here.
"""

import frappe

from sarathi_agpl_adapter.optional_apps import installed

ROLE = "Raven User"  # the role, and Raven's own role profile of the same name
NOT_PEOPLE = ("Administrator", "Guest")


def _adds_everybody() -> bool:
	return installed("raven") and bool(frappe.db.get_single_value("Raven Settings", "auto_add_system_users"))


def apply() -> None:
	"""after_migrate, which also runs when Raven is added to a site."""
	if not _adds_everybody():
		return
	from raven.api.raven_users import give_raven_access

	on_raven = set(frappe.get_all("Raven User", filters={"enabled": 1}, pluck="user"))
	with_role = set(frappe.get_all("Has Role", filters={"role": ROLE, "parenttype": "User"}, pluck="parent"))
	for name in frappe.get_all("User", filters={"enabled": 1, "user_type": "System User"}, pluck="name"):
		if name in NOT_PEOPLE or name in on_raven & with_role:
			continue
		if name not in on_raven and frappe.db.exists("Raven User", {"user": name}):
			continue  # disabled: their access was taken away
		frappe.db.savepoint("raven_access")
		try:
			give_raven_access(frappe.get_doc("User", name))
		except Exception:  # one incomplete User must not stop a customer's update
			frappe.db.rollback(save_point="raven_access")
			frappe.log_error(
				title="Raven access could not be given", reference_doctype="User", reference_name=name
			)


def add_role(doc, method=None) -> None:
	"""User, validate: before the save, so that the role is written with it."""
	if doc.name in NOT_PEOPLE or not doc.enabled or doc.user_type != "System User" or not _adds_everybody():
		return
	if frappe.db.exists("Raven User", {"user": doc.name}):
		return  # already on Raven, or taken off it
	if doc.role_profiles and ROLE not in [row.role_profile for row in doc.role_profiles]:
		doc.append("role_profiles", {"role_profile": ROLE})  # or the next save drops the role again
	if ROLE not in [row.role for row in doc.roles]:
		doc.append("roles", {"role": ROLE})
