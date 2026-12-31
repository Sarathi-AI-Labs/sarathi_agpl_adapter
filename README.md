# Sarathi AGPL adapter


Every Sarathi change for the **optional AGPL apps** (Frappe CRM, Frappe Helpdesk, Telephony and Raven) lives in this one app, so the upstream apps stay
unmodified. It is installed on **suite sites only**; the GPL adapter ([sarathi_erp_adapter](https://github.com/Sarathi-AI-Labs/sarathi_erp_adapter))
never names these apps and works the same on a site that has only the lite apps.

- Licence: **AGPL-3.0-only** (see `LICENSE`). Every source file carries an SPDX header.
- It needs `sarathi_erp_adapter` installed first (`required_apps`).
- Code that touches CRM or Helpdesk checks `installed("crm")` first and imports the app's modules inside the function that needs them
  (`tests/test_import_guard.py` fails the build otherwise).
- What it does today: sets the brand name each optional app shows, gives Telephony a **Calling** icon on the home page, lets
  Helpdesk search its help articles without RediSearch (`article_search.py`), gives everybody Raven is meant for its icon and role
  (`raven_access.py`), and shows the AGPL source offer and notices
  (desk About dialog and website footer), only on a site where an optional app is installed.

## Source offer (AGPL-3.0 section 13)

A site that runs one of these apps links, in its footer and About dialog, to the **source code** of the running release: the release page
lists every app in the image at its exact tag, with the build recipe, and a `THIRD-PARTY-NOTICES.md` asset. The upstream sources are
<https://github.com/frappe/crm>, <https://github.com/frappe/helpdesk>, <https://github.com/frappe/raven> and our fork
<https://github.com/Sarathi-AI-Labs/telephony>.

## Tests

```bash
python3 -m pip install pytest
python3 -m pytest tests -q          # unit tests, no bench needed
```

The bench tests (`bench --site <suite site> run-tests --app sarathi_agpl_adapter`, in `sarathi_agpl_adapter/tests/`) run in CI on the suite image once the repository
variable `SUITE_IMAGE` is set (platform story P5-12).

## Contributing

See `CONTRIBUTING.md`. Sign off every commit (`git commit -s`).
