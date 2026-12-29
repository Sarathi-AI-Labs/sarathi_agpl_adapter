# SPDX-License-Identifier: AGPL-3.0-only
import importlib

from conftest import install_fake_frappe

APP, SPACE = ("System Settings", "default_app"), ("User", "Administrator", "default_workspace")


def load(installed, values=None):
	install_fake_frappe(
		["frappe", "erpnext", *installed], {}, {("Workspace", "Home"): True, **(values or {})}
	)
	import sarathi_agpl_adapter.landing as landing

	return importlib.reload(landing)


def values():
	import frappe

	return frappe.db.values


def test_with_helpdesk_people_of_the_company_start_on_the_erp_desk():
	load(["helpdesk"]).apply()
	assert values()[APP] == "erpnext" and values()[SPACE] == "Home"


def test_a_choice_already_made_is_kept():
	load(["helpdesk"], {APP: "helpdesk", SPACE: "Selling"}).apply()
	assert values()[APP] == "helpdesk" and values()[SPACE] == "Selling"


def test_nothing_changes_without_helpdesk():
	load(["crm"]).apply()
	assert APP not in values() and SPACE not in values()


def test_a_missing_home_workspace_is_not_linked():
	load(["helpdesk"], {("Workspace", "Home"): False}).apply()
	assert SPACE not in values()


def test_install_and_migrate_both_apply_it(monkeypatch):
	landing = load(["helpdesk"])
	import sarathi_agpl_adapter.install as install

	importlib.reload(install)
	calls = []
	monkeypatch.setattr(install.branding, "apply", lambda: None)
	monkeypatch.setattr(landing, "apply", lambda: calls.append(1))
	install.after_install()
	install.after_migrate()
	assert calls == [1, 1]
