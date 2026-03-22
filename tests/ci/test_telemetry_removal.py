"""
Tests verifying that all telemetry, cloud sync, and external phone-home
code has been properly stripped from this fork.
"""

import os

import pytest


# ---------------------------------------------------------------------------
# Group 1: Import Smoke Tests
# ---------------------------------------------------------------------------


def test_import_telemetry_service():
	from browser_use.telemetry.service import ProductTelemetry

	assert ProductTelemetry is not None


def test_import_telemetry_views():
	from browser_use.telemetry.views import (
		AgentTelemetryEvent,
		BaseTelemetryEvent,
		CLITelemetryEvent,
		MCPClientTelemetryEvent,
		MCPServerTelemetryEvent,
	)

	assert BaseTelemetryEvent is not None
	assert AgentTelemetryEvent is not None
	assert CLITelemetryEvent is not None
	assert MCPClientTelemetryEvent is not None
	assert MCPServerTelemetryEvent is not None


def test_import_sync_service():
	from browser_use.sync.service import CloudSync

	assert CloudSync is not None


def test_import_sync_auth():
	from browser_use.sync.auth import CloudAuthConfig, DeviceAuthClient, TEMP_USER_ID

	assert DeviceAuthClient is not None
	assert CloudAuthConfig is not None
	assert TEMP_USER_ID == '99999999-9999-9999-9999-999999999999'


def test_import_config():
	from browser_use.config import CONFIG

	assert CONFIG is not None


def test_import_utils():
	from browser_use.utils import get_browser_use_version

	assert get_browser_use_version is not None


def test_import_tools_registry():
	from browser_use.tools.registry.service import Registry

	assert Registry is not None


def test_import_mcp_client():
	from browser_use.mcp.client import MCPClient

	assert MCPClient is not None


# ---------------------------------------------------------------------------
# Group 2: Config Defaults
# ---------------------------------------------------------------------------


def test_config_telemetry_disabled():
	from browser_use.config import CONFIG

	assert CONFIG.ANONYMIZED_TELEMETRY is False


def test_config_cloud_sync_disabled():
	from browser_use.config import CONFIG

	assert CONFIG.BROWSER_USE_CLOUD_SYNC is False


def test_config_version_check_disabled():
	from browser_use.config import CONFIG

	assert CONFIG.BROWSER_USE_VERSION_CHECK is False


def test_config_telemetry_ignores_env():
	"""Env var cannot override the hardcoded False."""
	old = os.environ.get('ANONYMIZED_TELEMETRY')
	try:
		os.environ['ANONYMIZED_TELEMETRY'] = 'true'
		from browser_use.config import OldConfig

		cfg = OldConfig()
		assert cfg.ANONYMIZED_TELEMETRY is False
	finally:
		if old is None:
			os.environ.pop('ANONYMIZED_TELEMETRY', None)
		else:
			os.environ['ANONYMIZED_TELEMETRY'] = old


# ---------------------------------------------------------------------------
# Group 3: No-Op Stub Behavior
# ---------------------------------------------------------------------------


def test_telemetry_capture_noop():
	from browser_use.telemetry.service import ProductTelemetry
	from browser_use.telemetry.views import CLITelemetryEvent

	t = ProductTelemetry()
	event = CLITelemetryEvent(
		version='0.0.0-test',
		action='test',
		mode='test',
	)
	# Should not raise
	t.capture(event)


def test_telemetry_flush_noop():
	from browser_use.telemetry.service import ProductTelemetry

	t = ProductTelemetry()
	# Should not raise
	t.flush()


async def test_cloud_sync_handle_event_noop():
	from bubus import BaseEvent
	from browser_use.sync.service import CloudSync

	sync = CloudSync()

	class DummyEvent(BaseEvent):
		pass

	# Should not raise
	await sync.handle_event(DummyEvent())


async def test_cloud_sync_authenticate_returns_false():
	from browser_use.sync.service import CloudSync

	sync = CloudSync()
	result = await sync.authenticate()
	assert result is False


def test_device_auth_client_not_authenticated():
	from browser_use.sync.auth import DeviceAuthClient

	client = DeviceAuthClient()
	assert client.is_authenticated is False


def test_device_auth_client_no_device_id():
	from browser_use.sync.auth import DeviceAuthClient

	client = DeviceAuthClient()
	assert client.device_id is None


def test_device_auth_client_empty_headers():
	from browser_use.sync.auth import DeviceAuthClient

	client = DeviceAuthClient()
	assert client.get_headers() == {}


# ---------------------------------------------------------------------------
# Group 4: Sandbox Guard
# ---------------------------------------------------------------------------


def test_sandbox_rejects_missing_server_url():
	"""Sandbox decorator must raise ValueError when no server_url is given."""
	old = os.environ.get('BROWSER_USE_API_KEY')
	try:
		os.environ['BROWSER_USE_API_KEY'] = 'fake-key-for-test'
		from browser_use.sandbox.sandbox import sandbox

		@sandbox(api_key='fake-key-for-test', server_url=None)
		async def dummy_func(browser):
			return 'should not reach here'

		with pytest.raises(ValueError, match='Sandbox remote execution requires an explicit server_url'):
			import asyncio

			asyncio.get_event_loop().run_until_complete(dummy_func())
	finally:
		if old is None:
			os.environ.pop('BROWSER_USE_API_KEY', None)
		else:
			os.environ['BROWSER_USE_API_KEY'] = old


# ---------------------------------------------------------------------------
# Group 5: No Posthog Dependency
# ---------------------------------------------------------------------------


def test_posthog_not_installed():
	"""posthog package should not be importable."""
	with pytest.raises(ImportError):
		import posthog  # noqa: F401


def test_pyproject_no_posthog():
	"""pyproject.toml should not reference posthog."""
	from pathlib import Path

	pyproject = Path(__file__).parent.parent.parent / 'pyproject.toml'
	content = pyproject.read_text()
	assert 'posthog' not in content
