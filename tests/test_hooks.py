# SPDX-License-Identifier: AGPL-3.0-only
import importlib

from conftest import install_fake_frappe


def hooks():
	install_fake_frappe(["frappe"])
	return importlib.import_module("sarathi_agpl_adapter.hooks")


def test_it_is_an_agpl_app_that_needs_the_gpl_adapter_first():
	h = hooks()
	assert h.app_license == "agpl-3.0" and h.required_apps == ["sarathi_erp_adapter"]


def test_every_hook_path_resolves_to_a_real_function():
	h = hooks()
	for name in ("boot_session", "update_website_context", "after_install", "after_migrate"):
		module, _, attr = getattr(h, name).rpartition(".")
		assert callable(getattr(importlib.import_module(module), attr)), name


def test_no_override_of_a_doctype_class_and_no_ui_script_hooks():
	h = hooks()
	assert not hasattr(h, "override_doctype_class") and not hasattr(h, "override_whitelisted_methods")


def test_every_declared_frappe_module_in_modules_txt_is_importable():
	from pathlib import Path

	root = Path(__file__).resolve().parents[1] / "sarathi_agpl_adapter"
	modules = [line.strip() for line in (root / "modules.txt").read_text().splitlines() if line.strip()]
	assert modules
	for title in modules:
		pkg = title.lower().replace(" ", "_")
		assert importlib.import_module(f"sarathi_agpl_adapter.{pkg}").__file__ is not None
