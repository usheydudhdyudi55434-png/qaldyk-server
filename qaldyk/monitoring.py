"""Application metrics for Prometheus and a health check for Docker and probes.

Prometheus scrapes /metrics from inside the Docker network. The endpoint is
refused for anything that came in through the public tunnel, so request
statistics never leave the server.
"""

import ipaddress
import logging
import os
import time

from django.db import connection
from django.http import HttpResponse, HttpResponseNotFound, JsonResponse
from django.views.decorators.cache import never_cache
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    REGISTRY,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from prometheus_client.core import GaugeMetricFamily

REQUESTS = Counter(
    "qaldyk_http_requests_total",
    "HTTP requests handled by Django.",
    ["method", "route", "status"],
)
LATENCY = Histogram(
    "qaldyk_http_request_duration_seconds",
    "Time Django spent producing a response.",
    ["method", "route"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)
IN_PROGRESS = Gauge(
    "qaldyk_http_requests_in_progress",
    "HTTP requests Django is handling right now.",
)
EXCEPTIONS = Counter(
    "qaldyk_http_exceptions_total",
    "Unhandled exceptions raised by views.",
    ["route", "exception"],
)
INFO = Gauge(
    "qaldyk_app_info",
    "Running version of the application.",
    ["version"],
)
INFO.labels(version=os.environ.get("APP_VERSION", "dev")).set(1)

# Paths that would only add noise to the request statistics
SKIPPED_PREFIXES = ("/metrics", "/static/", "/media/")

# Headers set by Cloudflare and reverse proxies: such a request came from outside
PROXY_HEADERS = ("HTTP_CF_CONNECTING_IP", "HTTP_X_FORWARDED_FOR", "HTTP_X_REAL_IP")


def _route(request):
    """The URL pattern, not the raw path, so /requests/5/ and /requests/6/ share a label."""
    match = getattr(request, "resolver_match", None)
    if match is None:
        return "<unmatched>"
    return "/" + (match.route or "")


class PrometheusMiddleware:
    """Counts every request and measures how long it took."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith(SKIPPED_PREFIXES):
            return self.get_response(request)

        started = time.perf_counter()
        IN_PROGRESS.inc()
        try:
            response = self.get_response(request)
        finally:
            IN_PROGRESS.dec()

        route = _route(request)
        LATENCY.labels(request.method, route).observe(time.perf_counter() - started)
        REQUESTS.labels(request.method, route, str(response.status_code)).inc()
        return response

    def process_exception(self, request, exception):
        EXCEPTIONS.labels(_route(request), type(exception).__name__).inc()


class BusinessCollector:
    """Reads a few counts from the database each time Prometheus scrapes."""

    def collect(self):
        # Imported here: the app registry is not ready when this module loads
        from django.db.models import Count
        from sensor.models import Container, ResidentRequest

        try:
            containers = Container.objects.count()
            by_status = dict(
                ResidentRequest.objects.order_by()
                .values_list("status")
                .annotate(total=Count("id"))
                .values_list("status", "total")
            )
        except Exception:  # The database being down is reported by /healthz/
            return

        yield GaugeMetricFamily(
            "qaldyk_containers", "Waste containers registered in the system.", value=containers
        )
        requests = GaugeMetricFamily(
            "qaldyk_resident_requests", "Resident requests by status.", labels=["status"]
        )
        for status in ResidentRequest.Status.values:
            requests.add_metric([status], by_status.get(status, 0))
        yield requests


_collector = BusinessCollector()
try:
    REGISTRY.register(_collector)
except ValueError:  # Already registered when the module is reloaded in tests
    pass


class SkipProbeRequests(logging.Filter):
    """Drops successful access-log lines for /metrics and /healthz/, which
    Prometheus, blackbox and Docker request every few seconds."""

    PROBE_PATHS = ('"GET /metrics ', '"GET /healthz/ ')

    def filter(self, record):
        if record.name != "django.server" or record.levelno >= logging.WARNING:
            return True
        message = record.getMessage()
        return not any(path in message for path in self.PROBE_PATHS)


def _from_inside(request):
    """True when the caller is on a private network and not behind a proxy."""
    if any(header in request.META for header in PROXY_HEADERS):
        return False
    try:
        address = ipaddress.ip_address(request.META.get("REMOTE_ADDR", ""))
    except ValueError:
        return False
    return address.is_private or address.is_loopback


@never_cache
def metrics(request):
    if not _from_inside(request):
        return HttpResponseNotFound()
    return HttpResponse(generate_latest(REGISTRY), content_type=CONTENT_TYPE_LATEST)


@never_cache
def healthz(request):
    """200 when the application and its database answer, 503 otherwise."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JsonResponse({"status": "error", "database": "unavailable"}, status=503)
    return JsonResponse(
        {"status": "ok", "database": "ok", "version": os.environ.get("APP_VERSION", "dev")}
    )
