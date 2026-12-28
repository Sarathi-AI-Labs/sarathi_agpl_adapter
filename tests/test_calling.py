# SPDX-License-Identifier: AGPL-3.0-only
"""The Calling icon on the home page: Telephony has no page and no icon of its own."""

import importlib
from pathlib import Path

import pytest
from conftest import install_fake_frappe

ROOT = Path(__file__).resolve().parents[1] / "sarathi_agpl_adapter"


def allowed(installed, roles):
	frappe = install_fake_frappe(installed)
	frappe.get_roles = lambda: roles
	import sarathi_agpl_adapter.calling as calling

	return importlib.reload(calling).has_app_permission()


@pytest.mark.parametrize("role", ["System Manager", "TP Manager", "TP Agent"])
def test_people_who_may_read_the_call_log_see_the_icon(role):
	assert allowed(["telephony"], ["Employee", role]) is True


def test_nobody_else_sees_it():
	assert allowed(["telephony"], ["Employee"]) is False


def test_it_goes_when_calling_is_switched_off():
	assert allowed(["crm"], ["System Manager"]) is False


def test_the_icon_opens_the_call_log_and_its_picture_exists():
	install_fake_frappe(["frappe"])
	(icon,) = importlib.import_module("sarathi_agpl_adapter.hooks").add_to_apps_screen
	assert icon["title"] == "Calling" and icon["route"] == "/desk/tp-call-log"
	# Frappe finds an app's page by this name, so it must be the app that carries the hook
	assert icon["name"] == "sarathi_agpl_adapter"
	assert (ROOT / "public" / icon["logo"].removeprefix("/assets/sarathi_agpl_adapter/")).is_file()
	module, _, attr = icon["has_permission"].rpartition(".")
	assert callable(getattr(importlib.import_module(module), attr))
