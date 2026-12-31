# SPDX-License-Identifier: AGPL-3.0-only
"""Frappe hooks of the Sarathi AGPL adapter (story P5-13, architecture sections 3.1 and 4.4).

Every Sarathi change for the optional AGPL apps (CRM, Helpdesk, Telephony, Raven) lives in this app, so upstream stays unmodified and the GPL
adapter never mentions them. This app is installed on suite sites only. Same rules as the GPL adapter: `extend_doctype_class`
for behaviour, idempotent Python in `install`, fixtures filtered by explicit "Sarathi" names, no UI scripts.
"""

app_name = "sarathi_agpl_adapter"
app_title = "Sarathi AGPL Adapter"
app_publisher = "Sarathi-AI-Labs"
app_description = "Sarathi changes for the optional AGPL apps (CRM, Helpdesk, Telephony, Raven)"
app_email = "noreply@sarathi-ai-labs.invalid"
app_license = "agpl-3.0"

# The GPL adapter comes first on every site; this one only adds to it.
required_apps = ["sarathi_erp_adapter"]

# Telephony has no icon of its own (calling.py). The name must be this app's: Frappe looks an app's page up by it.
add_to_apps_screen = [
	{
		"name": "sarathi_agpl_adapter",
		"logo": "/assets/sarathi_agpl_adapter/images/calling.svg",
		"title": "Calling",
		"route": "/desk/tp-call-log",
		"has_permission": "sarathi_agpl_adapter.calling.has_app_permission",
	}
]

# Source offer and notices (AGPL section 13): the About dialog and the website footer.
boot_session = "sarathi_agpl_adapter.notices.boot_session"
update_website_context = "sarathi_agpl_adapter.notices.update_website_context"

after_install = "sarathi_agpl_adapter.install.after_install"
after_migrate = "sarathi_agpl_adapter.install.after_migrate"

# Help articles are searched with Frappe's SQLite search, because Valkey has no RediSearch (P8-23, article_search.py).
sqlite_search = ["sarathi_agpl_adapter.article_search.ArticleIndex"]
before_request = ["sarathi_agpl_adapter.article_search.use_sqlite"]
before_job = ["sarathi_agpl_adapter.article_search.use_sqlite"]

# Raven's role is saved with the person, or Raven opens nothing for them (P8-24, raven_access.py).
doc_events = {"User": {"validate": "sarathi_agpl_adapter.raven_access.add_role"}}
