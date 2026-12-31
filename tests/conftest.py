# SPDX-License-Identifier: AGPL-3.0-only
"""These tests run with plain pytest, no bench: a small stand-in for `frappe` is put in place before the package is imported.
The bench tests on a suite site arrive with story P5-15."""

import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class FakeMeta:
	def __init__(self, fields):
		self._fields = set(fields)

	def has_field(self, name):
		return name in self._fields


class FakeDB:
	def __init__(self, doctypes=None, values=None):
		self.doctypes = doctypes or {}  # doctype -> fields
		self.values = values or {}  # (doctype, field) -> value
		self.writes = []

	def exists(self, kind, name):
		return name in self.doctypes if kind == "DocType" else bool(self.values.get((kind, name)))

	def get_value(self, doctype, name, field):
		return self.values.get((doctype, name, field))

	def set_value(self, doctype, name, field, value):
		self.writes.append((doctype, name, field, value))
		self.values[(doctype, name, field)] = value

	def get_single_value(self, doctype, field):
		return self.values.get((doctype, field))

	def set_single_value(self, doctype, field, value):
		self.writes.append((doctype, field, value))
		self.values[(doctype, field)] = value


def install_fake_frappe(installed=(), doctypes=None, values=None):
	frappe = types.ModuleType("frappe")
	frappe.db = FakeDB(doctypes, values)
	frappe.get_installed_apps = lambda: list(installed)
	frappe.get_meta = lambda doctype: FakeMeta(frappe.db.doctypes[doctype])

	def throw(message):
		raise RuntimeError(message)

	frappe.throw = throw
	sys.modules["frappe"] = frappe
	# Frappe's search engine, which article_search.py builds on; the bench tests use the real one.
	engine = types.ModuleType("frappe.search.sqlite_search")
	engine.SQLiteSearch = type("SQLiteSearch", (), {})
	sys.modules["frappe.search"] = types.ModuleType("frappe.search")
	sys.modules["frappe.search.sqlite_search"] = engine
	return frappe
