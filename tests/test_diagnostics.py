"""Exercise real coordinator/entity reporting without connecting to the inverter."""
import importlib
from types import SimpleNamespace

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.esy_sunhome.coordinator import ESYSunhomeCoordinator, TelemetryData


@pytest.fixture
def coordinator(hass):
    entry = MockConfigEntry(domain="esy_sunhome", data={"device_id": "test-device"})
    entry.add_to_hass(hass)
    result = ESYSunhomeCoordinator(hass, SimpleNamespace(device_id="test-device"), "test-sn", entry)
    return result


async def test_diagnostics_can_be_loaded_in_executor(hass):
    # The upstream runtime import references a non-existent coordinator class.
    module = await hass.async_add_executor_job(importlib.import_module, "custom_components.esy_sunhome.diagnostics")
    assert callable(module.async_get_config_entry_diagnostics)


async def test_diagnostics_exports_telemetry_after_preload(hass, coordinator):
    import sys
    from custom_components.esy_sunhome import _preimport_modules

    await hass.async_add_executor_job(_preimport_modules)
    module = sys.modules["custom_components.esy_sunhome.diagnostics"]
    coordinator.data = TelemetryData({"batterySoc": 70, "code": "Emergency Mode"})
    coordinator.config_entry.runtime_data = coordinator
    result = await module.async_get_config_entry_diagnostics(hass, coordinator.config_entry)
    assert result["parsed_values"]["batterySoc"] == 70
    assert result["parsed_values"]["code"] == "Emergency Mode"
