"""
Cloud sync service — stripped in this fork. All methods are no-ops.
"""

import logging

from bubus import BaseEvent

from browser_use.sync.auth import DeviceAuthClient

logger = logging.getLogger(__name__)


class CloudSync:
	"""No-op stub. Cloud sync has been removed from this fork."""

	def __init__(self, base_url: str | None = None, allow_session_events_for_auth: bool = False):
		self.base_url = base_url or ''
		self.session_id: str | None = None
		self.allow_session_events_for_auth = allow_session_events_for_auth
		self.auth_flow_active = False
		self.enabled = False
		self.auth_client = DeviceAuthClient()

	async def handle_event(self, event: BaseEvent) -> None:
		pass

	def set_auth_flow_active(self) -> None:
		pass

	async def authenticate(self, show_instructions: bool = True) -> bool:
		return False
