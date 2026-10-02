"""Exercise real coordinator/entity reporting without connecting to the inverter."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.esy_sunhome.coordinator import ESYSunhomeCoordinator, TelemetryData
from custom_components.esy_sunhome.select import ModeSelect
from custom_components.esy_sunhome.sensor import BatteryPowerSensor, GridPowerSensor, LoadPowerSensor
from .test_partial_telemetry import make_parser, frame, segment


@pytest.fixture
def coordinator(hass):
    entry = MockConfigEntry(domain="esy_sunhome", data={"device_id": "test-device"})
    entry.add_to_hass(hass)
    result = ESYSunhomeCoordinator(hass, SimpleNamespace(device_id="test-device"), "test-sn", entry)
    result.parser = make_parser()
    return result


async def test_partial_frames_preserve_sensor_and_select_state(coordinator):
    mode = ModeSelect(coordinator, coordinator.config_entry)
    sensors = [BatteryPowerSensor(coordinator), GridPowerSensor(coordinator), LoadPowerSensor(coordinator)]
    for entity in [mode, *sensors]:
        # Only HA state-machine publication is replaced; decoding, merging and
        # the entity callbacks are real. No MQTT/API write method is called.
        entity.async_write_ha_state = Mock()

    await coordinator._process_telemetry(frame(segment(5, 3), segment(28, 5, 6100), segment(40, 4900, 1200)))
    for entity in [mode, *sensors]:
        entity._handle_coordinator_update()
    assert mode.current_option == "Electricity Sell Mode"
    assert [s.native_value for s in sensors] == [6100, -4900, 1200]
    for packet in [frame(segment(32, 70), segment(6, 2), segment(5, 1, count=821)), b"short", frame()]:
        await coordinator._process_telemetry(packet)
        for entity in [mode, *sensors]:
            entity._handle_coordinator_update()
        assert mode.current_option == "Electricity Sell Mode"
        assert [s.native_value for s in sensors] == [6100, -4900, 1200]
    await coordinator._process_telemetry(frame(segment(5, 4), segment(28, 0, 0), segment(40, 0, 0)))
    for entity in [mode, *sensors]:
        entity._handle_coordinator_update()
    assert mode.current_option == "Emergency Mode"
    assert [s.native_value for s in sensors] == [0, 0, 0]


def test_telemetry_data_is_a_snapshot():
    cache = {"batterySoc": 70, "code": "Emergency Mode"}
    published = TelemetryData(cache)
    cache.update({"batterySoc": 50, "code": "Regular Mode"})
    assert published.batterySoc == published.get("batterySoc") == 70
    assert published.code == published.get("code") == "Emergency Mode"


async def test_coordinator_preserves_previous_published_snapshot(coordinator):
    await coordinator._process_telemetry(frame(segment(32, 70)))
    previous = coordinator.data
    await coordinator._process_telemetry(frame(segment(32, 50)))
    assert previous.batterySoc == previous.get("batterySoc") == 70
    assert coordinator.data.batterySoc == coordinator.data.get("batterySoc") == 50
