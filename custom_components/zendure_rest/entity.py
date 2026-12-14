"""Basis-Entitäten."""
from __future__ import annotations

from typing import Any

from homeassistant.const import CONF_HOST
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ZendureCoordinator


class ZendureEntity(CoordinatorEntity[ZendureCoordinator]):
    """Entität, die am Hauptgerät hängt und ein Property aus 'properties' liest."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ZendureCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_unique_id = f"{coordinator.sn}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.sn)},
            manufacturer="Zendure",
            model=coordinator.data.get("product"),
            name=coordinator.config_entry.title,
            serial_number=coordinator.sn,
            configuration_url=f"http://{coordinator.config_entry.data[CONF_HOST]}",
        )

    @property
    def raw(self) -> Any:
        return self.coordinator.data["properties"].get(self._key)

    @property
    def available(self) -> bool:
        return super().available and self._key in self.coordinator.data["properties"]


class ZendurePackEntity(CoordinatorEntity[ZendureCoordinator]):
    """Entität eines Akku-Packs (eigenes Gerät, via Hauptgerät verbunden)."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ZendureCoordinator, pack_sn: str, key: str) -> None:
        super().__init__(coordinator)
        self._pack_sn = pack_sn
        self._key = key
        self._attr_unique_id = f"{pack_sn}_{key}"
        pack = coordinator.data["packs"].get(pack_sn, {})

        # "via_device" in DeviceInfo ist veraltet (endet mit HA 2027.8).
        # Stattdessen das Hauptgerät in der Device Registry nachschlagen bzw. anlegen
        # und das Pack-Gerät direkt mit "via_device_id" registrieren.
        registry = dr.async_get(coordinator.hass)
        entry_id = coordinator.config_entry.entry_id
        main_device = registry.async_get_or_create(
            config_entry_id=entry_id,
            identifiers={(DOMAIN, coordinator.sn)},
        )
        registry.async_get_or_create(
            config_entry_id=entry_id,
            identifiers={(DOMAIN, pack_sn)},
            manufacturer="Zendure",
            model=str(pack.get("packType", "Batteriepack")),
            name=f"Pack {pack_sn[-4:]}",
            serial_number=pack_sn,
            via_device_id=main_device.id,
        )
        # Das Gerät existiert jetzt; die Entität verknüpft sich nur über die Identifier.
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, pack_sn)})

    @property
    def raw(self) -> Any:
        return self.coordinator.data["packs"].get(self._pack_sn, {}).get(self._key)

    @property
    def available(self) -> bool:
        return super().available and self.raw is not None
