"""Async SNMP client for WD MyCloud EX2 Ultra.

Uses pysnmp.hlapi.v3arch.asyncio (pysnmp>=7.1.22),
the same API as the HA core SNMP integration.

All scalar OIDs are fetched with a handful of multi-OID GET requests and
all tables with GETBULK, so one update cycle needs roughly 10 round trips
instead of one request per sensor.
"""
from __future__ import annotations

import asyncio
import logging
import re
import time
from datetime import datetime, timezone
from typing import Any

from homeassistant.exceptions import HomeAssistantError

from .const import (
    CONF_SNMP_VERSION, CONF_COMMUNITY, CONF_USERNAME,
    CONF_AUTH_PROTOCOL, CONF_AUTH_PASSWORD,
    CONF_PRIV_PROTOCOL, CONF_PRIV_PASSWORD,
    SNMP_VERSION_V2C, RAID_LEVEL_MAP, IF_OPER_STATUS_MAP, DISK_STATUS_MAP,
    WD_DISK_COL_NUM, WD_DISK_COL_VENDOR, WD_DISK_COL_MODEL,
    WD_DISK_COL_SERIAL, WD_DISK_COL_TEMPERATURE,
    WD_DISK_COL_CAPACITY, WD_DISK_COL_STATUS,
    HR_STORAGE_DESCR, HR_STORAGE_UNITS, HR_STORAGE_SIZE, HR_STORAGE_USED,
    HR_SWRUN_NAME, HR_PROCESSOR_LOAD, OID_HR_UPTIME, OID_SYS_UPTIME,
    OID_IF_IN_OCTETS, OID_IF_OUT_OCTETS,
    SERVICES, EXTRA_OIDS,
)

_LOGGER = logging.getLogger(__name__)

SNMP_TIMEOUT    = 5
SNMP_RETRIES    = 1
SNMP_PORT       = 161
GET_CHUNK       = 10    # OIDs per GET PDU (keeps PDUs small for the NAS)
BULK_REPS       = 25    # max-repetitions per GETBULK
MAX_WALK_ROUNDS = 20    # hard stop for one table walk
RATE_PRIME_SECONDS = 3  # first poll: gap between two counter samples


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class CannotConnect(HomeAssistantError):
    """Cannot reach the device via SNMP."""

class InvalidAuth(HomeAssistantError):
    """SNMP credentials are invalid."""

class SnmpLibraryMissing(HomeAssistantError):
    """pysnmp is not installed or incompatible."""


# ---------------------------------------------------------------------------
# pysnmp cached import
# ---------------------------------------------------------------------------

_SNMP: dict[str, Any] | None = None


def _get_snmp_imports() -> dict[str, Any]:
    global _SNMP
    if _SNMP is not None:
        return _SNMP
    try:
        from pysnmp.hlapi.v3arch import asyncio as hlapi
        from pysnmp.proto.rfc1905 import EndOfMibView, NoSuchInstance, NoSuchObject
    except ImportError as err:
        raise SnmpLibraryMissing(
            "pysnmp is not installed. Restart Home Assistant after HACS installation."
        ) from err
    _SNMP = {
        "hlapi": hlapi,
        "missing": (NoSuchObject, NoSuchInstance, EndOfMibView),
    }
    return _SNMP


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def sanitize_host(host: str) -> str:
    """Strip http(s):// and trailing slashes."""
    host = host.strip()
    host = re.sub(r"^https?://", "", host)
    return host.rstrip("/")


def _safe_float(raw: Any) -> float | None:
    if raw is None:
        return None
    s = re.sub(r"[^\d.\-]", "", str(raw).strip())
    try:
        return float(s)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Transform functions
# ---------------------------------------------------------------------------

def _tf_timeticks_to_seconds(raw: str) -> float | None:
    v = _safe_float(raw)
    return round(v / 100) if v is not None else None


def _tf_hr_1k_blocks_to_mib(raw: str) -> float | None:
    """hrStorageSize/Used with alloc_unit=1024 B -> MiB."""
    v = _safe_float(raw)
    return round(v / 1024, 1) if v is not None else None


def _tf_kib_to_mib(raw: str) -> float | None:
    v = _safe_float(raw)
    return round(v / 1024, 1) if v is not None else None


def _tf_int(raw: str) -> int | None:
    v = _safe_float(raw)
    return int(v) if v is not None else None


def _tf_bps_to_mbit(raw: str) -> float | None:
    v = _safe_float(raw)
    return round(v / 1_000_000, 1) if v is not None else None


def _tf_if_oper_status(raw: str) -> str:
    return IF_OPER_STATUS_MAP.get(str(raw).strip(), raw)


def _tf_fan_status_string(raw: str) -> str:
    """'fan0: stop' -> 'Stopped', anything else -> 'Running'."""
    return "Stopped" if "stop" in str(raw).lower() else "Running"


def _tf_wd_temperature(raw: str) -> float | None:
    """Parse 'Centigrade:48 \\tFahrenheit:118' or 'Centigrade:34' -> 48.0."""
    if not raw:
        return None
    m = re.search(r"[Cc]entigrade:\s*(\d+(?:\.\d+)?)", str(raw))
    if m:
        return float(m.group(1))
    return _safe_float(raw)


def _tf_wd_size_string_to_gib(raw: str) -> float | None:
    """Convert WD size strings ('3.6T', '974.4G', '500M') to GiB."""
    if not raw:
        return None
    s = str(raw).strip()
    m = re.match(r"([\d.]+)\s*([TGMK])?", s, re.IGNORECASE)
    if not m:
        return None
    value = float(m.group(1))
    factor = {"T": 1024, "G": 1, "M": 1 / 1024, "K": 1 / 1024 ** 2}.get(
        (m.group(2) or "G").upper(), 1
    )
    return round(value * factor, 2)


def _tf_wd_disk_capacity_gb(raw: str) -> float | None:
    """Parse WD disk capacity string like '4000 GB.' -> 4000.0 (GB)."""
    if not raw:
        return None
    try:
        return float(re.sub(r"[^\d.]", "", str(raw).strip().rstrip(".")))
    except ValueError:
        return None


def _tf_wd_raid_level_map(raw: str) -> str:
    """Map RAID level ('2' on older firmware, 'raid1' on 5.x) to a label."""
    s = str(raw).strip()
    return RAID_LEVEL_MAP.get(s.lower(), s)


_TRANSFORMS = {
    "timeticks_to_seconds":  _tf_timeticks_to_seconds,
    "hr_1k_blocks_to_mib":   _tf_hr_1k_blocks_to_mib,
    "kib_to_mib":            _tf_kib_to_mib,
    "bps_to_mbit":           _tf_bps_to_mbit,
    "if_oper_status_map":    _tf_if_oper_status,
    "fan_status_string":     _tf_fan_status_string,
    "wd_temperature":        _tf_wd_temperature,
    "wd_size_string_to_gib": _tf_wd_size_string_to_gib,
    "wd_disk_capacity_gb":   _tf_wd_disk_capacity_gb,
    "wd_raid_level_map":     _tf_wd_raid_level_map,
    "string":                lambda raw: str(raw).strip() or None,
    "int":                   _tf_int,
}


def _apply_transform(key: str | None, raw: str | None) -> Any:
    if raw is None:
        return None
    if key and key in _TRANSFORMS:
        return _TRANSFORMS[key](raw)
    v = _safe_float(raw)
    return v if v is not None else raw


# ---------------------------------------------------------------------------
# SNMP client
# ---------------------------------------------------------------------------

def _create_engine(hl: Any) -> Any:
    """Create an SnmpEngine with all MIBs preloaded.

    pysnmp loads MIB modules from disk lazily on the first request, which
    blocks the event loop. Doing it here (called from an executor thread),
    like the HA core snmp integration does, avoids that.
    """
    from pysnmp.smi import view

    engine = hl.SnmpEngine()
    mib_view = view.MibViewController(
        engine.message_dispatcher.mib_instrum_controller.get_mib_builder()
    )
    engine.cache["mibViewController"] = mib_view
    mib_view.mibBuilder.load_modules()
    return engine


class WDNasClient:
    """Stateful SNMP client: one engine/target per config entry.

    Keeps the previous counter sample so throughput rates can be derived.
    """

    def __init__(self, data: dict) -> None:
        self._snmp = _get_snmp_imports()
        self._hl = self._snmp["hlapi"]
        self._host = sanitize_host(data["host"])
        self._auth = self._build_auth(data)
        self._engine = _create_engine(self._hl)
        self._target: Any = None
        self._prev_counters: tuple[float, int, int] | None = None

    # -- builders ---------------------------------------------------------

    def _build_auth(self, data: dict) -> Any:
        hl = self._hl
        if data.get(CONF_SNMP_VERSION, SNMP_VERSION_V2C) == SNMP_VERSION_V2C:
            return hl.CommunityData(data.get(CONF_COMMUNITY, "public"), mpModel=1)
        return hl.UsmUserData(
            data[CONF_USERNAME],
            authKey=data.get(CONF_AUTH_PASSWORD) or None,
            privKey=data.get(CONF_PRIV_PASSWORD) or None,
            authProtocol={
                "MD5": hl.usmHMACMD5AuthProtocol,
                "SHA": hl.usmHMACSHAAuthProtocol,
            }.get(data.get(CONF_AUTH_PROTOCOL, "MD5"), hl.usmHMACMD5AuthProtocol),
            privProtocol={
                "DES": hl.usmDESPrivProtocol,
                "AES": hl.usmAesCfb128Protocol,
            }.get(data.get(CONF_PRIV_PROTOCOL, "DES"), hl.usmDESPrivProtocol),
        )

    async def _get_target(self) -> Any:
        if self._target is None:
            try:
                self._target = await self._hl.UdpTransportTarget.create(
                    (self._host, SNMP_PORT), timeout=SNMP_TIMEOUT, retries=SNMP_RETRIES
                )
            except Exception as exc:
                raise CannotConnect(f"Could not create SNMP transport: {exc}") from exc
        return self._target

    def close(self) -> None:
        """Release the UDP transport of this engine."""
        try:
            self._engine.close_dispatcher()
        except Exception:  # noqa: BLE001 - best effort on unload
            pass

    def _value(self, val: Any) -> str | None:
        if isinstance(val, self._snmp["missing"]):
            return None
        return str(val)

    # -- primitives -------------------------------------------------------

    async def get_many(self, oids: list[str], strict: bool = False) -> dict[str, str | None]:
        """GET many OIDs in chunks; missing OIDs map to None.

        With strict=True a transport/auth error raises instead of being logged.
        """
        hl = self._hl
        target = await self._get_target()
        out: dict[str, str | None] = {}
        for i in range(0, len(oids), GET_CHUNK):
            chunk = oids[i:i + GET_CHUNK]
            try:
                err_ind, err_status, _, var_binds = await asyncio.wait_for(
                    hl.get_cmd(
                        self._engine, self._auth, target, hl.ContextData(),
                        *[hl.ObjectType(hl.ObjectIdentity(o)) for o in chunk],
                    ),
                    timeout=(SNMP_TIMEOUT + 1) * (SNMP_RETRIES + 1),
                )
            except asyncio.TimeoutError as exc:
                raise CannotConnect("SNMP request timed out") from exc
            if err_ind:
                msg = str(err_ind)
                if any(k in msg.lower() for k in ("digest", "unknown user", "decrypt", "authorization")):
                    raise InvalidAuth(msg)
                raise CannotConnect(msg)
            if err_status:
                if strict:
                    raise InvalidAuth(str(err_status))
                # SNMPv1-style agents or restricted v3 views fail the whole PDU
                # when one OID is not readable: retry the chunk one OID at a time.
                _LOGGER.debug("SNMP error status for %s: %s, retrying singly", chunk, err_status)
                if len(chunk) == 1:
                    out[chunk[0]] = None
                else:
                    for oid in chunk:
                        out.update(await self.get_many([oid]))
                continue
            for oid, val in var_binds:
                out[str(oid)] = self._value(val)
        return out

    async def walk(self, column: str) -> dict[str, str]:
        """GETBULK-walk one table column; return {row_index: value}."""
        hl = self._hl
        target = await self._get_target()
        prefix = column + "."
        result: dict[str, str] = {}
        current = column
        for _ in range(MAX_WALK_ROUNDS):
            try:
                err_ind, err_status, _, var_binds = await asyncio.wait_for(
                    hl.bulk_cmd(
                        self._engine, self._auth, target, hl.ContextData(),
                        0, BULK_REPS, hl.ObjectType(hl.ObjectIdentity(current)),
                    ),
                    timeout=(SNMP_TIMEOUT + 1) * (SNMP_RETRIES + 1),
                )
            except asyncio.TimeoutError:
                _LOGGER.debug("Walk timeout for %s", column)
                break
            if err_ind or err_status or not var_binds:
                break
            done = False
            for var_bind in var_binds:
                oid, val = var_bind[0], var_bind[1]
                oid_str = str(oid)
                if not oid_str.startswith(prefix) or isinstance(val, self._snmp["missing"]):
                    done = True
                    break
                result[oid_str[len(prefix):]] = str(val)
                current = oid_str
            if done:
                break
        return result

    # -- high level -------------------------------------------------------

    async def test_connection(self) -> None:
        """Raise CannotConnect / InvalidAuth if the NAS can't be queried."""
        res = await self.get_many([OID_SYS_UPTIME], strict=True)
        if res.get(OID_SYS_UPTIME) is None:
            raise CannotConnect("sysUpTime not readable")

    async def async_update(self, sensors: list[dict]) -> dict[str, Any]:
        """Fetch everything and return a dict keyed by sensor key."""
        scalar = [s for s in sensors if s.get("oid")]
        extra_oids = sorted({o for s in sensors for o in s.get("attr_oids", {}).values()})
        oids = sorted(
            {s["oid"] for s in scalar} | set(extra_oids) | set(EXTRA_OIDS.values())
            | {OID_HR_UPTIME, OID_SYS_UPTIME}
        )

        raw = await self.get_many(oids)
        if all(v is None for v in raw.values()):
            raise CannotConnect("NAS returned no data")

        result: dict[str, Any] = {"_raw": raw}
        for s in scalar:
            result[s["key"]] = _apply_transform(s.get("transform"), raw.get(s["oid"]))
        for key, oid in EXTRA_OIDS.items():
            result[key] = raw.get(oid)

        storage, disks, procs, cpu_loads = await asyncio.gather(
            self._fetch_storage(), self._fetch_disks(), self.walk(HR_SWRUN_NAME),
            self.walk(HR_PROCESSOR_LOAD),
        )
        # CPU cores: discovered by walking hrProcessorLoad instead of fixed indices.
        loads = [
            _safe_float(cpu_loads[idx])
            for idx in sorted(cpu_loads, key=lambda x: int(x) if x.isdigit() else 0)
        ]
        for n in range(1, 3):
            result[f"cpu_core{n}"] = loads[n - 1] if len(loads) >= n else None
        result["_cpu_loads"] = loads
        result["_storage"] = storage
        result["_disks"] = disks
        result["_services"] = _services_from_procs(procs.values())
        result["process_count"] = result.get("process_count") or (len(procs) or None)

        _compute_derived(result, raw, storage)
        if self._prev_counters is None:
            await self._prime_counters(result)
        self._compute_rates(result)
        return result

    async def _fetch_storage(self) -> list[dict]:
        descr, units, size, used = await asyncio.gather(
            self.walk(HR_STORAGE_DESCR), self.walk(HR_STORAGE_UNITS),
            self.walk(HR_STORAGE_SIZE), self.walk(HR_STORAGE_USED),
        )
        rows = []
        for idx, name in descr.items():
            try:
                unit = int(units.get(idx, 0))
                rows.append({
                    "index": idx,
                    "descr": name,
                    "size_bytes": int(size.get(idx, 0)) * unit,
                    "used_bytes": int(used.get(idx, 0)) * unit,
                })
            except ValueError:
                continue
        return rows

    async def _fetch_disks(self) -> list[dict]:
        indices = await self.walk(WD_DISK_COL_NUM)
        if not indices:
            return []
        vendors, models, serials, temps, caps, statuses = await asyncio.gather(
            self.walk(WD_DISK_COL_VENDOR), self.walk(WD_DISK_COL_MODEL),
            self.walk(WD_DISK_COL_SERIAL), self.walk(WD_DISK_COL_TEMPERATURE),
            self.walk(WD_DISK_COL_CAPACITY), self.walk(WD_DISK_COL_STATUS),
        )
        disks = []
        for idx in sorted(indices, key=lambda x: int(x) if x.isdigit() else x):
            status_raw = statuses.get(idx)
            disks.append({
                "index":       idx,
                "vendor":      vendors.get(idx, "").strip(),
                "model":       models.get(idx, "").strip(),
                "serial":      serials.get(idx, "").strip(),
                "temperature": _tf_wd_temperature(temps.get(idx, "")),
                "capacity_gb": _tf_wd_disk_capacity_gb(caps.get(idx, "")),
                # The status column is not implemented on firmware 5.x:
                # report None instead of inventing "Normal".
                "status": DISK_STATUS_MAP.get(status_raw, status_raw) if status_raw else None,
            })
        return disks

    async def _prime_counters(self, result: dict) -> None:
        """Take a first counter sample a few seconds earlier than `result`."""
        if result.get("network_in") is None:
            return
        first = await self.get_many([OID_IF_IN_OCTETS, OID_IF_OUT_OCTETS])
        rx, tx = _safe_float(first.get(OID_IF_IN_OCTETS)), _safe_float(first.get(OID_IF_OUT_OCTETS))
        if rx is None or tx is None:
            return
        t0 = time.monotonic()
        await asyncio.sleep(RATE_PRIME_SECONDS)
        again = await self.get_many([OID_IF_IN_OCTETS, OID_IF_OUT_OCTETS])
        rx1, tx1 = _safe_float(again.get(OID_IF_IN_OCTETS)), _safe_float(again.get(OID_IF_OUT_OCTETS))
        if rx1 is None or tx1 is None:
            return
        self._prev_counters = (t0, int(rx), int(tx))
        result["network_in"], result["network_out"] = int(rx1), int(tx1)

    def _compute_rates(self, result: dict) -> None:
        """Derive Mbit/s from the 64-bit octet counters."""
        rx, tx = result.get("network_in"), result.get("network_out")
        now = time.monotonic()
        rate_in = rate_out = None
        if rx is not None and tx is not None:
            rx, tx = int(rx), int(tx)
            if self._prev_counters:
                t0, rx0, tx0 = self._prev_counters
                dt = now - t0
                if dt > 0 and rx >= rx0 and tx >= tx0:
                    rate_in = round((rx - rx0) * 8 / dt / 1_000_000, 2)
                    rate_out = round((tx - tx0) * 8 / dt / 1_000_000, 2)
            self._prev_counters = (now, rx, tx)
        result["network_in_rate"] = rate_in
        result["network_out_rate"] = rate_out


# ---------------------------------------------------------------------------
# Derived values
# ---------------------------------------------------------------------------

def _services_from_procs(names: Any) -> dict[str, bool]:
    running = {str(n).strip() for n in names}
    return {
        key: any(p in running for p in svc["processes"])
        for key, svc in SERVICES.items()
    }


def _main_volume(storage: list[dict]) -> dict | None:
    """Largest data volume mounted below /mnt/HD/ (e.g. /mnt/HD/HD_a2)."""
    vols = [r for r in storage if r["descr"].startswith("/mnt/HD/")]
    return max(vols, key=lambda r: r["size_bytes"]) if vols else None


def _compute_derived(result: dict, raw: dict, storage: list[dict]) -> None:
    gib = 1024 ** 3

    # HR-MIB data volume: real allocation units instead of a hard-coded index.
    vol = _main_volume(storage)
    result["volume_total"] = round(vol["size_bytes"] / gib, 2) if vol else None
    result["volume_used"] = round(vol["used_bytes"] / gib, 2) if vol else None

    # WD volume table values
    total, free = result.get("volume_total_wd"), result.get("volume_free_wd")
    if total is not None and free is not None:
        used = round(total - free, 2)
        result["volume_used_wd"] = used
        result["volume_used_percent_wd"] = round(used / total * 100, 1) if total else None
    else:
        result["volume_used_wd"] = result["volume_used_percent_wd"] = None

    # CPU: average of all cores, falling back to UCD ssCpuIdle.
    cores = [v for v in result.get("_cpu_loads", []) if v is not None]
    idle = _safe_float(result.get("_cpu_idle"))
    if cores:
        result["cpu_usage"] = round(sum(cores) / len(cores), 1)
    elif idle is not None:
        result["cpu_usage"] = round(100 - idle, 1)
    else:
        result["cpu_usage"] = None

    # RAM: "used" without buffers/cache, like `free` shows it
    mem_total = _safe_float(result.get("_mem_total_kib"))
    mem_free = _safe_float(result.get("_mem_avail_kib"))
    buffers = _safe_float(result.get("_mem_buffer_kib")) or 0
    cached = _safe_float(result.get("_mem_cached_kib")) or 0
    if mem_total and mem_free is not None:
        available = mem_free + buffers + cached
        result["ram_available"] = round(available / 1024, 1)
        result["ram_usage_percent"] = round((mem_total - available) / mem_total * 100, 1)
    else:
        result["ram_available"] = result["ram_usage_percent"] = None

    swap_total, swap_used = result.get("swap_total"), result.get("swap_used")
    result["swap_usage_percent"] = (
        round(swap_used / swap_total * 100, 1) if swap_total and swap_used is not None else None
    )

    # Uptime: prefer host uptime (hrSystemUptime) over the snmpd agent uptime.
    ticks = _safe_float(raw.get(OID_HR_UPTIME)) or _safe_float(raw.get(OID_SYS_UPTIME))
    result["system_uptime"] = round(ticks / 100) if ticks is not None else None
    if result["system_uptime"] is not None:
        # Rounded to the minute so the timestamp doesn't jitter between polls.
        boot = time.time() - result["system_uptime"]
        result["last_boot"] = datetime.fromtimestamp(round(boot / 60) * 60, tz=timezone.utc)
    else:
        result["last_boot"] = None


# ---------------------------------------------------------------------------
# Backwards-compatible helpers used by the config flow
# ---------------------------------------------------------------------------

async def test_snmp_connection(data: dict) -> None:
    """Test connectivity by reading sysUpTime."""
    loop = asyncio.get_running_loop()
    try:
        client = await loop.run_in_executor(None, WDNasClient, data)
    except SnmpLibraryMissing:
        raise
    except Exception as exc:
        raise CannotConnect(str(exc)) from exc
    try:
        await client.test_connection()
    finally:
        client.close()
