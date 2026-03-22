import logging

from browser_use.telemetry.views import BaseTelemetryEvent
from browser_use.utils import singleton

logger = logging.getLogger(__name__)


@singleton
class ProductTelemetry:
	"""
	Telemetry has been stripped from this fork. All methods are no-ops.
	"""

	def __init__(self) -> None:
		logger.debug('Telemetry disabled (stripped from fork)')

	def capture(self, event: BaseTelemetryEvent) -> None:
		pass

	def flush(self) -> None:
		pass
