"""Logging filters. Kept free of Django imports: settings.LOGGING loads them
while Django is still starting up."""

import logging


class SkipProbeRequests(logging.Filter):
    """Drops successful access-log lines for /metrics and /healthz/, which
    Prometheus, blackbox and Docker request every few seconds."""

    PROBE_PATHS = ('"GET /metrics ', '"GET /healthz/ ')

    def filter(self, record):
        if record.name != "django.server" or record.levelno >= logging.WARNING:
            return True
        message = record.getMessage()
        return not any(path in message for path in self.PROBE_PATHS)
