# SPDX-License-Identifier: AGPL-3.0-only
"""Install and migrate hooks. Both run on every migrate, so everything here is safe to run again."""

from sarathi_agpl_adapter import branding, landing, raven_access


def setup() -> None:
	branding.apply()
	landing.apply()
	raven_access.apply()


def after_install() -> None:
	setup()


def after_migrate() -> None:
	setup()
