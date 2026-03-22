"""
OAuth2 Device Authorization — stripped in this fork. All classes are no-op stubs.
"""

from pydantic import BaseModel

# Temporary user ID kept for backward compat with code that references it
TEMP_USER_ID = '99999999-9999-9999-9999-999999999999'


class CloudAuthConfig(BaseModel):
	"""No-op stub. Cloud auth has been removed from this fork."""

	api_token: str | None = None
	user_id: str | None = None

	@classmethod
	def load_from_file(cls) -> 'CloudAuthConfig':
		return cls()

	def save_to_file(self) -> None:
		pass


class DeviceAuthClient:
	"""No-op stub. Device auth has been removed from this fork."""

	def __init__(self, base_url: str | None = None, http_client: object | None = None):
		self.base_url = base_url or ''
		self.client_id = 'library'
		self.scope = 'read write'
		self.http_client = http_client
		self.temp_user_id = TEMP_USER_ID
		self.device_id: str | None = None
		self.auth_config = CloudAuthConfig()

	@property
	def is_authenticated(self) -> bool:
		return False

	@property
	def api_token(self) -> str | None:
		return None

	@property
	def user_id(self) -> str:
		return self.temp_user_id

	async def authenticate(self, agent_session_id: str | None = None, show_instructions: bool = True) -> bool:
		return False

	def get_headers(self) -> dict[str, str]:
		return {}

	def clear_auth(self) -> None:
		pass
