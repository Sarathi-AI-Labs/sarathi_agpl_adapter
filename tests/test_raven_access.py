# SPDX-License-Identifier: AGPL-3.0-only
"""Story P8-24: people who were on the site before Raven get it too, and new people get it with its role saved."""

import importlib
import sys
import types

from conftest import install_fake_frappe


class Row(types.SimpleNamespace):
	pass


class User:
	def __init__(self, name, roles=(), profiles=(), enabled=1, user_type="System User"):
		self.name, self.enabled, self.user_type = name, enabled, user_type
		self.roles = [Row(role=r) for r in roles]
		self.role_profiles = [Row(role_profile=p) for p in profiles]

	def append(self, table, row):
		getattr(self, table).append(Row(**row))

	def role_names(self):
		return [r.role for r in self.roles]


def load(users=(), raven_users=None, auto_add=1, installed=("frappe", "raven"), fails=()):
	"""raven_users: name -> enabled. Returns the module and the names Raven's own function was called for."""
	frappe = install_fake_frappe(installed, values={("Raven Settings", "auto_add_system_users"): auto_add})
	have, given, by_name = dict(raven_users or {}), [], {u.name: u for u in users}
	frappe.db.exists = lambda kind, name: (name["user"] if isinstance(name, dict) else name) in have
	frappe.db.savepoint = lambda name: None
	frappe.db.rollback = lambda save_point: None
	frappe.errors = []
	frappe.log_error = lambda **kw: frappe.errors.append(kw)
	frappe.get_doc = lambda doctype, name: by_name[name]

	def get_all(doctype, filters=None, pluck=None):
		if doctype == "Raven User":
			return [n for n, enabled in have.items() if enabled]
		if doctype == "Has Role":
			return [u.name for u in users if "Raven User" in u.role_names()]
		return [u.name for u in users if u.enabled and u.user_type == "System User"]

	frappe.get_all = get_all

	def give_raven_access(doc):
		if doc.name in fails:
			raise ValueError("no email")
		given.append(doc.name)

	api = types.ModuleType("raven.api.raven_users")
	api.give_raven_access = give_raven_access
	sys.modules.update(
		{
			"raven": types.ModuleType("raven"),
			"raven.api": types.ModuleType("raven.api"),
			"raven.api.raven_users": api,
		}
	)
	sys.modules.pop("sarathi_agpl_adapter.raven_access", None)
	return importlib.import_module("sarathi_agpl_adapter.raven_access"), given, frappe


def teardown_function():
	for name in ("raven", "raven.api", "raven.api.raven_users"):
		sys.modules.pop(name, None)


def test_someone_from_before_raven_and_someone_without_the_saved_role_get_access():
	module, given, _ = load(
		[User("old@x"), User("half@x"), User("fine@x", ["Raven User"])], {"half@x": 1, "fine@x": 1}
	)
	module.apply()
	assert given == ["old@x", "half@x"]


def test_someone_whose_access_was_taken_away_does_not_get_it_back():
	module, given, _ = load([User("gone@x")], {"gone@x": 0})
	module.apply()
	assert given == []


def test_administrator_website_users_and_disabled_people_are_left_alone():
	module, given, _ = load(
		[
			User("Administrator"),
			User("Guest"),
			User("web@x", user_type="Website User"),
			User("off@x", enabled=0),
		]
	)
	module.apply()
	assert given == []


def test_nothing_happens_when_the_company_adds_people_itself_or_has_no_raven():
	for kw in ({"auto_add": 0}, {"installed": ("frappe", "crm")}):
		user = User("old@x")
		module, given, _ = load([user], **kw)
		module.apply()
		module.add_role(user)
		assert given == [] and user.roles == []


def test_one_person_who_cannot_be_added_does_not_stop_an_update():
	module, given, frappe = load([User("bad@x"), User("good@x")], fails=["bad@x"])
	module.apply()
	assert given == ["good@x"] and len(frappe.errors) == 1


def test_a_new_person_is_saved_with_the_role_once():
	user = User("new@x")
	module, _, _ = load([user])
	module.add_role(user, "validate")
	module.add_role(user, "validate")
	assert user.role_names() == ["Raven User"]


def test_with_role_profiles_ravens_profile_is_added_beside_them():
	user = User("new@x", ["Sales User"], ["Sales"])
	module, _, _ = load([user])
	module.add_role(user)
	module.add_role(user)
	assert [p.role_profile for p in user.role_profiles] == ["Sales", "Raven User"]
	assert user.role_names() == ["Sales User", "Raven User"]


def test_taking_the_role_away_from_someone_on_raven_is_respected():
	user = User("was@x")
	module, _, _ = load([user], {"was@x": 1})
	module.add_role(user)
	assert user.roles == []


def test_a_website_user_and_administrator_get_no_role_when_saved():
	for user in (User("web@x", user_type="Website User"), User("Administrator"), User("off@x", enabled=0)):
		module, _, _ = load([user])
		module.add_role(user)
		assert user.roles == []


def test_it_runs_on_every_migrate_and_every_save_of_a_user():
	load()
	hooks = importlib.reload(importlib.import_module("sarathi_agpl_adapter.hooks"))
	assert hooks.doc_events == {"User": {"validate": "sarathi_agpl_adapter.raven_access.add_role"}}
	sys.modules.pop("sarathi_agpl_adapter.install", None)
	install = importlib.import_module("sarathi_agpl_adapter.install")
	called = []
	install.branding.apply = install.landing.apply = lambda: None
	install.raven_access.apply = lambda: called.append(1)
	install.after_migrate()
	assert called == [1]
