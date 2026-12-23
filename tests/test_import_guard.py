# SPDX-License-Identifier: AGPL-3.0-only
"""Story P5-13: code that touches CRM or Helpdesk imports inside the function that needs it (architecture section 4.4), so
this app, and every site that lacks CRM or Helpdesk, can import every module of it."""

import ast
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1] / "sarathi_agpl_adapter"
OPTIONAL = {"crm", "helpdesk", "raven", "telephony"}


def top_level_imports(tree):
	for node in tree.body:
		if isinstance(node, ast.Import):
			yield from (a.name for a in node.names)
		elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
			yield node.module


def test_no_module_imports_an_optional_app_at_the_top_of_the_file():
	offenders = []
	for path in sorted(PACKAGE.rglob("*.py")):
		for name in top_level_imports(ast.parse(path.read_text())):
			if name.split(".")[0] in OPTIONAL:
				offenders.append(f"{path.name}: {name}")
	assert offenders == []


def test_the_guard_would_catch_a_planted_top_level_import():
	planted = ast.parse("import crm\nfrom helpdesk.helpdesk import x\n\ndef f():\n\timport crm.api\n")
	assert set(top_level_imports(planted)) == {"crm", "helpdesk.helpdesk"}


def test_the_package_imports_cleanly_on_a_site_without_the_optional_apps():
	import sys

	from conftest import install_fake_frappe

	install_fake_frappe(["frappe", "erpnext"])
	for name in (
		"sarathi_agpl_adapter.hooks",
		"sarathi_agpl_adapter.install",
		"sarathi_agpl_adapter.notices",
	):
		sys.modules.pop(name, None)
		__import__(name)
	assert not (OPTIONAL & set(sys.modules))
