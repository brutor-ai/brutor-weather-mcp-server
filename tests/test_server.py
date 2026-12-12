# Copyright 2026 Brutor AI Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Offline tests of weather-mcp-server-remote.py.

No test reaches the network: httpx.AsyncClient is replaced by one whose
transport answers the Nominatim and Open-Meteo requests from fixed data.
"""

import asyncio
import importlib.util
import sys
from pathlib import Path

import httpx
import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "weather-mcp-server-remote.py"

BERLIN = [{"lat": "52.5170365", "lon": "13.3888599", "display_name": "Berlin, Deutschland"}]
CURRENT = {"current_weather": {"temperature": 7.4, "weathercode": 2, "windspeed": 11.2}}


def load_server(name="weather_server"):
    """Import the script (its file name is not a module name) as a fresh module."""
    spec = importlib.util.spec_from_file_location(name, SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    return module


@pytest.fixture
def server():
    return load_server()


def fake_services(monkeypatch, server, handler):
    """Route every request of the tool's httpx.AsyncClient to handler; return the requests seen."""
    seen = []
    real_client = httpx.AsyncClient

    def record(request):
        seen.append(request)
        return handler(request)

    def client(*args, **kwargs):
        return real_client(*args, transport=httpx.MockTransport(record), **kwargs)

    monkeypatch.setattr(server.httpx, "AsyncClient", client)
    return seen


def answer(geocoding, weather):
    def handler(request):
        if request.url.host == "nominatim.openstreetmap.org":
            return httpx.Response(200, json=geocoding)
        if request.url.host == "api.open-meteo.com":
            return httpx.Response(200, json=weather)
        return httpx.Response(404)

    return handler


def call(server, city):
    return asyncio.run(server.get_current_weather(city))


def test_the_server_exposes_one_tool_named_get_current_weather(server):
    tools = asyncio.run(server.mcp.list_tools())
    assert [t.name for t in tools] == ["get_current_weather"]
    schema = tools[0].inputSchema
    assert schema["required"] == ["city"]
    assert schema["properties"]["city"]["type"] == "string"


def test_host_and_port_default_to_all_interfaces_and_3012(monkeypatch):
    monkeypatch.delenv("MCP_HOST", raising=False)
    monkeypatch.delenv("MCP_PORT", raising=False)
    server = load_server()
    assert (server.HOST, server.PORT) == ("0.0.0.0", 3012)
    assert (server.mcp.settings.host, server.mcp.settings.port) == ("0.0.0.0", 3012)


def test_host_and_port_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("MCP_HOST", "127.0.0.1")
    monkeypatch.setenv("MCP_PORT", "3099")
    server = load_server()
    assert (server.mcp.settings.host, server.mcp.settings.port) == ("127.0.0.1", 3099)


def test_a_city_is_geocoded_then_its_current_weather_is_summarised(monkeypatch, server):
    seen = fake_services(monkeypatch, server, answer(BERLIN, CURRENT))

    text = call(server, "Berlin")

    assert "Berlin, Deutschland" in text
    assert "Current Temperature: 7.4°C" in text
    assert "Weather Conditions: Partly cloudy" in text
    assert "Wind Speed: 11.2 km/h" in text
    assert "Coordinates: 52.5170365, 13.3888599" in text

    geocode, forecast = seen
    assert geocode.url.path == "/search"
    assert dict(geocode.url.params) == {"q": "Berlin", "format": "json", "limit": "1"}
    assert geocode.headers["User-Agent"] == "MCP Weather Assistant"
    assert forecast.url.path == "/v1/forecast"
    assert forecast.url.params["latitude"] == "52.5170365"
    assert forecast.url.params["longitude"] == "13.3888599"
    assert forecast.url.params["current_weather"] == "true"


def test_an_unknown_city_is_reported_without_a_weather_request(monkeypatch, server):
    seen = fake_services(monkeypatch, server, answer([], CURRENT))

    text = call(server, "Nowhere-at-all")

    assert text == "Could not find location data for 'Nowhere-at-all'. Please check the city name and try again."
    assert len(seen) == 1


def test_an_unlisted_weather_code_reads_unknown_conditions(monkeypatch, server):
    weather = {"current_weather": {"temperature": 1.0, "weathercode": 99, "windspeed": 0.0}}
    fake_services(monkeypatch, server, answer(BERLIN, weather))

    assert "Weather Conditions: Unknown conditions" in call(server, "Berlin")


def test_a_failing_service_is_reported_as_text_not_raised(monkeypatch, server):
    fake_services(monkeypatch, server, lambda request: httpx.Response(503))

    assert call(server, "Berlin").startswith("Error fetching weather data: ")
