"""Operating mode must come from observed mode telemetry."""
from types import SimpleNamespace
from unittest.mock import Mock

from custom_components.esy_sunhome.coordinator import TelemetryData
from custom_components.esy_sunhome.select import ModeSelect
from .test_threephase_decode import _decode


def test_status_only_packet_does_not_invent_mode():
    result = _decode(1, {"systemRunStatus": 2})
    assert "code" not in result
    assert "systemRunMode" not in result


def test_zero_is_a_real_operating_mode():
    result = _decode(1, {"systemRunMode": 0})
    assert result["code"] == "Battery Priority Mode"
    assert result["systemRunMode"] == 0
    assert "systemRunStatus" not in result


def test_select_starts_unknown_and_retains_reported_mode():
    entry = SimpleNamespace(data={"device_id": "test-device"})
    coordinator = SimpleNamespace(api=SimpleNamespace(device_id="test-device"),
                                  config_entry=entry, data=TelemetryData({}),
                                  bem_active=False)
    mode = ModeSelect(coordinator, entry)
    mode.async_write_ha_state = Mock()
    assert mode.current_option is None
    coordinator.data = TelemetryData({"code": "Emergency Mode"})
    mode._handle_coordinator_update()
    coordinator.data = TelemetryData({"batterySoc": 50})
    mode._handle_coordinator_update()
    assert mode.current_option == "Emergency Mode"
    assert mode.async_write_ha_state.call_count == 2
