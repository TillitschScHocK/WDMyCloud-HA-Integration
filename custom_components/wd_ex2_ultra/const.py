"""Constants for the WD MyCloud EX2 Ultra integration."""

from homeassistant.const import (
    UnitOfDataRate,
    UnitOfInformation,
    UnitOfTemperature,
    UnitOfTime,
)

DOMAIN = "wd_ex2_ultra"

# Config keys
CONF_SNMP_VERSION   = "snmp_version"
CONF_HOST           = "host"
CONF_COMMUNITY      = "community"
CONF_USERNAME       = "username"
CONF_AUTH_PROTOCOL  = "auth_protocol"
CONF_AUTH_PASSWORD  = "auth_password"
CONF_PRIV_PROTOCOL  = "priv_protocol"
CONF_PRIV_PASSWORD  = "priv_password"
CONF_SCAN_INTERVAL  = "scan_interval"

# SNMP versions
SNMP_VERSION_V2C = "SNMPv2c"
SNMP_VERSION_V3  = "SNMPv3"

# Auth / Privacy protocols
AUTH_PROTOCOLS = ["MD5", "SHA"]
PRIV_PROTOCOLS = ["DES", "AES"]

# Polling interval options (seconds)
SCAN_INTERVAL_OPTIONS = [30, 60, 120]
DEFAULT_SCAN_INTERVAL = 60

# ============================================================
# WD MYCLOUDEX2ULTRA-MIB base OID
# enterprises(1.3.6.1.4.1) . WD(5127) . 1.1.1.8.1
# ============================================================
WD_NAS_AGENT = "1.3.6.1.4.1.5127.1.1.1.8.1"

# Scalar WD OIDs
WD_OID_SYSTEM_TEMP    = WD_NAS_AGENT + ".7.0"    # mycloudex2ultraTemperature
WD_OID_FAN_STATUS     = WD_NAS_AGENT + ".8.0"    # mycloudex2ultraFanStatus
# WD Volume scalars (fixed index 1 = Volume 1)
WD_OID_VOL_TOTAL      = WD_NAS_AGENT + ".9.1.5.1"  # e.g. "3.6T"
WD_OID_VOL_FREE       = WD_NAS_AGENT + ".9.1.6.1"  # e.g. "974.4G"
WD_OID_VOL_RAIDLEVEL  = WD_NAS_AGENT + ".9.1.4.1"  # e.g. "2" = RAID 1

# WD Disk Table columns  (walk, no .0)
WD_DISK_COL_NUM         = WD_NAS_AGENT + ".10.1.1"
WD_DISK_COL_VENDOR      = WD_NAS_AGENT + ".10.1.2"
WD_DISK_COL_MODEL       = WD_NAS_AGENT + ".10.1.3"
WD_DISK_COL_SERIAL      = WD_NAS_AGENT + ".10.1.4"
WD_DISK_COL_TEMPERATURE = WD_NAS_AGENT + ".10.1.5"  # e.g. "Centigrade:34"
WD_DISK_COL_CAPACITY    = WD_NAS_AGENT + ".10.1.6"  # e.g. "4000 GB."
WD_DISK_COL_STATUS      = WD_NAS_AGENT + ".10.1.7"  # e.g. "0" = Normal

DISK_STATUS_MAP = {
    "0": "Normal",
    "1": "Good",
    "2": "Degraded",
    "3": "Failure",
}

# WD Volume Table columns  (walk) - kept for RAID level walk if needed
WD_VOL_COL_NUM       = WD_NAS_AGENT + ".9.1.1"
WD_VOL_COL_NAME      = WD_NAS_AGENT + ".9.1.2"
WD_VOL_COL_FSTYPE    = WD_NAS_AGENT + ".9.1.3"
WD_VOL_COL_RAIDLEVEL = WD_NAS_AGENT + ".9.1.4"
WD_VOL_COL_SIZE      = WD_NAS_AGENT + ".9.1.5"
WD_VOL_COL_FREESPACE = WD_NAS_AGENT + ".9.1.6"

# Older firmware reports a number, firmware 5.x reports the md level string.
RAID_LEVEL_MAP = {
    "0": "JBOD",
    "1": "RAID 0",
    "2": "RAID 1",
    "3": "RAID 5",
    "4": "RAID 10",
    "jbod": "JBOD",
    "linear": "Spanning",
    "raid0": "RAID 0",
    "raid1": "RAID 1",
    "raid5": "RAID 5",
    "raid10": "RAID 10",
}

IF_OPER_STATUS_MAP = {
    "1": "up",
    "2": "down",
    "3": "testing",
    "4": "unknown",
    "5": "dormant",
    "6": "notPresent",
    "7": "lowerLayerDown",
}

# ============================================================
# HR-MIB  (HOST-RESOURCES-MIB)
# hrStorage allocation units from live SNMP dump:
#   index 1  (Physical memory)  = 1024 B  -> KiB -> MiB
#   index 6  (Memory buffers)   = 1024 B
#   index 7  (Cached memory)    = 1024 B
#   index 10 (Swap space)       = 1024 B
#   index 57 (/mnt/HD/HD_a2)    = 512 B   -> blocks -> GiB
# ============================================================
HR_STORAGE_DESCR  = "1.3.6.1.2.1.25.2.3.1.3"
HR_STORAGE_UNITS  = "1.3.6.1.2.1.25.2.3.1.4"
HR_STORAGE_SIZE   = "1.3.6.1.2.1.25.2.3.1.5"
HR_STORAGE_USED   = "1.3.6.1.2.1.25.2.3.1.6"
HR_PROCESSOR_LOAD = "1.3.6.1.2.1.25.3.3.1.2"
HR_SWRUN_NAME     = "1.3.6.1.2.1.25.4.2.1.2"

OID_SYS_UPTIME    = "1.3.6.1.2.1.1.3.0"     # snmpd agent uptime
OID_HR_UPTIME     = "1.3.6.1.2.1.25.1.1.0"  # host (kernel) uptime

# WD identity scalars
WD_OID_SW_VERSION = WD_NAS_AGENT + ".2.0"   # e.g. "5.33.103 (5.33.103.1112.2026)"
WD_OID_HOSTNAME   = WD_NAS_AGENT + ".3.0"
WD_OID_VOL_NAME   = WD_NAS_AGENT + ".9.1.2.1"
WD_OID_VOL_FSTYPE = WD_NAS_AGENT + ".9.1.3.1"
OID_SYS_DESCR     = "1.3.6.1.2.1.1.1.0"
OID_IF_MAC        = "1.3.6.1.2.1.2.2.1.6.2"
OID_IF_IN_OCTETS  = "1.3.6.1.2.1.31.1.1.1.6.2"   # ifHCInOctets (egiga0)
OID_IF_OUT_OCTETS = "1.3.6.1.2.1.31.1.1.1.10.2"  # ifHCOutOctets (egiga0)
UCD_CPU_IDLE      = "1.3.6.1.4.1.2021.11.11.0"   # ssCpuIdle (%)

# UCD-SNMP-MIB (net-snmp) memory + load
UCD_MEM_TOTAL     = "1.3.6.1.4.1.2021.4.5.0"   # memTotalReal (KiB)
UCD_MEM_AVAIL     = "1.3.6.1.4.1.2021.4.6.0"   # memAvailReal (KiB, truly free)
UCD_MEM_BUFFER    = "1.3.6.1.4.1.2021.4.14.0"  # memBuffer (KiB)
UCD_MEM_CACHED    = "1.3.6.1.4.1.2021.4.15.0"  # memCached (KiB)
UCD_LOAD          = "1.3.6.1.4.1.2021.10.1.3"  # laLoad.1/.2/.3

# Values that are fetched but not exposed as their own sensor
EXTRA_OIDS = {
    "_mem_total_kib":  UCD_MEM_TOTAL,
    "_mem_avail_kib":  UCD_MEM_AVAIL,
    "_mem_buffer_kib": UCD_MEM_BUFFER,
    "_mem_cached_kib": UCD_MEM_CACHED,
    "_hostname":       WD_OID_HOSTNAME,
    "_sys_descr":      OID_SYS_DESCR,
    "_mac":            OID_IF_MAC,
    "_cpu_idle":       UCD_CPU_IDLE,
}

# NAS services detected through hrSWRunName (running process list).
# "default": whether the binary sensor is enabled by default.
SERVICES = {
    "smb":    {"name": "SMB Service",   "processes": ["smbd"], "default": True},
    "nfs":    {"name": "NFS Service",   "processes": ["nfsd", "rpc.mountd"], "default": True},
    "ssh":    {"name": "SSH Service",   "processes": ["sshd"], "default": True},
    "ftp":    {"name": "FTP Service",   "processes": ["pure-ftpd", "proftpd", "vsftpd"], "default": True},
    "dlna":   {"name": "DLNA Media Server", "processes": ["twonkyserver", "twonkystarter", "minidlnad"], "default": True},
    "afp":    {"name": "AFP Service",   "processes": ["afpd", "netatalk"], "default": False},
    "plex":   {"name": "Plex Media Server", "processes": ["Plex Media Server", "Plex Media Serv"], "default": False},
    "itunes": {"name": "iTunes Server", "processes": ["forked-daapd", "mt-daapd", "owntone"], "default": False},
}

# ============================================================
# Static SENSORS list
# transform keys must match the _apply_transform() dispatcher
# in snmp_helper.py.
# "computed" entries have no OID; their value is calculated
# inside fetch_snmp_data() after all OIDs are fetched.
# ============================================================
SENSORS = [
    # --- System ---
    {
        "key": "system_uptime",
        "name": "System Uptime",
        "oid": None,
        "computed": True,
        "unit": UnitOfTime.SECONDS,
        "device_class": "duration",
        "state_class": None,
        "icon": "mdi:timer-outline",
        "entity_category": "diagnostic",
    },
    # --- CPU (hrProcessorLoad) ---
    {
        "key": "cpu_core1",
        "name": "CPU Core 1",
        "oid": None,
        "computed": True,
        "unit": "%",
        "icon": "mdi:cpu-64-bit",
        "device_class": None,
        "state_class": "measurement",
    },
    {
        "key": "cpu_core2",
        "name": "CPU Core 2",
        "oid": None,
        "computed": True,
        "unit": "%",
        "icon": "mdi:cpu-64-bit",
        "device_class": None,
        "state_class": "measurement",
    },
    # --- RAM (hrStorageTable, alloc_unit = 1024 B) ---
    {
        "key": "ram_total",
        "entity_category": "diagnostic",
        "name": "RAM Total",
        "oid": HR_STORAGE_SIZE + ".1",
        "unit": UnitOfInformation.MEBIBYTES,
        "icon": "mdi:memory",
        "device_class": "data_size",
        "state_class": "measurement",
        "transform": "hr_1k_blocks_to_mib",
    },
    {
        "key": "ram_used",
        "name": "RAM Used",
        "oid": HR_STORAGE_USED + ".1",
        "unit": UnitOfInformation.MEBIBYTES,
        "icon": "mdi:memory",
        "device_class": "data_size",
        "state_class": "measurement",
        "transform": "hr_1k_blocks_to_mib",
    },
    {
        "key": "ram_cache",
        "name": "RAM Cache",
        "oid": HR_STORAGE_USED + ".7",
        "unit": UnitOfInformation.MEBIBYTES,
        "icon": "mdi:memory",
        "device_class": "data_size",
        "state_class": "measurement",
        "transform": "hr_1k_blocks_to_mib",
    },
    {
        "key": "ram_buffer",
        "name": "RAM Buffer",
        "oid": HR_STORAGE_USED + ".6",
        "unit": UnitOfInformation.MEBIBYTES,
        "icon": "mdi:memory",
        "device_class": "data_size",
        "state_class": "measurement",
        "transform": "hr_1k_blocks_to_mib",
    },
    # --- Swap (hrStorageTable, alloc_unit = 1024 B) ---
    {
        "key": "swap_total",
        "entity_category": "diagnostic",
        "name": "Swap Total",
        "oid": HR_STORAGE_SIZE + ".10",
        "unit": UnitOfInformation.MEBIBYTES,
        "icon": "mdi:swap-horizontal",
        "device_class": "data_size",
        "state_class": "measurement",
        "transform": "hr_1k_blocks_to_mib",
    },
    {
        "key": "swap_used",
        "name": "Swap Used",
        "oid": HR_STORAGE_USED + ".10",
        "unit": UnitOfInformation.MEBIBYTES,
        "icon": "mdi:swap-horizontal",
        "device_class": "data_size",
        "state_class": "measurement",
        "transform": "hr_1k_blocks_to_mib",
    },
    # --- Processes ---
    {
        "key": "process_count",
        "entity_category": "diagnostic",
        "name": "Process Count",
        "oid": "1.3.6.1.2.1.25.1.6.0",
        "unit": None,
        "icon": "mdi:format-list-numbered",
        "device_class": None,
        "state_class": "measurement",
        "transform": "int",
        "precision": 0,
    },
    # --- HR-MIB main data volume (largest /mnt/HD/* entry, real alloc units) ---
    {
        "key": "volume_total",
        "enabled_default": False,
        "name": "Volume Total (HR)",
        "oid": None,
        "computed": True,
        "unit": UnitOfInformation.GIBIBYTES,
        "icon": "mdi:nas",
        "device_class": "data_size",
        "state_class": "measurement",
    },
    {
        "key": "volume_used",
        "enabled_default": False,
        "name": "Volume Used (HR)",
        "oid": None,
        "computed": True,
        "unit": UnitOfInformation.GIBIBYTES,
        "icon": "mdi:nas",
        "device_class": "data_size",
        "state_class": "measurement",
    },
    # --- WD Volume (fixed OID index 1, string values like '3.6T' / '974.4G') ---
    {
        "key": "volume_total_wd",
        "name": "Volume Total Size",
        "oid": WD_OID_VOL_TOTAL,
        "attr_oids": {"volume_name": WD_OID_VOL_NAME, "filesystem": WD_OID_VOL_FSTYPE},
        "unit": UnitOfInformation.GIBIBYTES,
        "icon": "mdi:nas",
        "device_class": "data_size",
        "state_class": "measurement",
        "transform": "wd_size_string_to_gib",
    },
    {
        "key": "volume_free_wd",
        "name": "Volume Free",
        "oid": WD_OID_VOL_FREE,
        "unit": UnitOfInformation.GIBIBYTES,
        "icon": "mdi:nas",
        "device_class": "data_size",
        "state_class": "measurement",
        "transform": "wd_size_string_to_gib",
    },
    {
        "key": "volume_used_wd",
        "name": "Volume Used",
        "oid": None,
        "unit": UnitOfInformation.GIBIBYTES,
        "icon": "mdi:nas",
        "device_class": "data_size",
        "state_class": "measurement",
        "computed": True,
    },
    {
        "key": "volume_used_percent_wd",
        "name": "Volume Used Percent",
        "oid": None,
        "unit": "%",
        "icon": "mdi:chart-pie",
        "device_class": None,
        "state_class": "measurement",
        "computed": True,
    },
    # --- WD Volume RAID Level ---
    {
        "key": "volume_raid_level",
        "entity_category": "diagnostic",
        "name": "Volume RAID Level",
        "oid": WD_OID_VOL_RAIDLEVEL,
        "unit": None,
        "icon": "mdi:shield-half-full",
        "device_class": None,
        "state_class": None,
        "transform": "wd_raid_level_map",
    },
    # --- Network (IF-MIB, interface index 2 = egiga0) ---
    {
        "key": "network_in",
        "name": "Network In (egiga0)",
        "oid": "1.3.6.1.2.1.31.1.1.1.6.2",
        "unit": UnitOfInformation.BYTES,
        "icon": "mdi:download-network",
        "device_class": "data_size",
        "state_class": "total_increasing",
        "transform": "int",
        "precision": 0,
    },
    {
        "key": "network_out",
        "name": "Network Out (egiga0)",
        "oid": "1.3.6.1.2.1.31.1.1.1.10.2",
        "unit": UnitOfInformation.BYTES,
        "icon": "mdi:upload-network",
        "device_class": "data_size",
        "state_class": "total_increasing",
        "transform": "int",
        "precision": 0,
    },
    {
        "key": "network_speed",
        "entity_category": "diagnostic",
        "name": "LAN Speed",
        "oid": "1.3.6.1.2.1.2.2.1.5.2",
        "unit": "Mbit/s",
        "icon": "mdi:ethernet",
        "device_class": None,
        "state_class": "measurement",
        "transform": "bps_to_mbit",
    },
    {
        "key": "network_status",
        "name": "LAN Status",
        "oid": "1.3.6.1.2.1.2.2.1.8.2",
        "unit": None,
        "icon": "mdi:lan",
        "device_class": None,
        "state_class": None,
        "transform": "if_oper_status_map",
    },
    {
        "key": "network_in_discards",
        "entity_category": "diagnostic",
        "name": "Network In Discards (egiga0)",
        "oid": "1.3.6.1.2.1.2.2.1.13.2",
        "unit": None,
        "icon": "mdi:alert-network",
        "device_class": None,
        "state_class": "total_increasing",
        "transform": "int",
        "precision": 0,
    },
    {
        "key": "network_in_errors",
        "entity_category": "diagnostic",
        "name": "Network In Errors (egiga0)",
        "oid": "1.3.6.1.2.1.2.2.1.14.2",
        "unit": None,
        "icon": "mdi:network-off",
        "device_class": None,
        "state_class": "total_increasing",
        "transform": "int",
        "precision": 0,
    },
    {
        "key": "network_out_errors",
        "entity_category": "diagnostic",
        "name": "Network Out Errors (egiga0)",
        "oid": "1.3.6.1.2.1.2.2.1.20.2",
        "unit": None,
        "icon": "mdi:network-off",
        "device_class": None,
        "state_class": "total_increasing",
        "transform": "int",
        "precision": 0,
    },
    # --- WD-specific scalars ---
    {
        "key": "system_temperature",
        "name": "System Temperature",
        "oid": WD_OID_SYSTEM_TEMP,
        "unit": UnitOfTemperature.CELSIUS,
        "icon": "mdi:thermometer",
        "device_class": "temperature",
        "state_class": "measurement",
        "transform": "wd_temperature",
    },
    {
        "key": "fan_status",
        "name": "Fan Status",
        "oid": WD_OID_FAN_STATUS,
        "unit": None,
        "icon": "mdi:fan",
        "device_class": None,
        "state_class": None,
        "transform": "fan_status_string",
    },

    # --- New in 1.2: aggregated / derived values ---
    {
        "key": "cpu_usage",
        "name": "CPU Usage",
        "oid": None,
        "computed": True,
        "unit": "%",
        "icon": "mdi:cpu-64-bit",
        "device_class": None,
        "state_class": "measurement",
    },
    {
        "key": "load_1",
        "name": "Load Average (1 min)",
        "oid": UCD_LOAD + ".1",
        "unit": None,
        "icon": "mdi:gauge",
        "device_class": None,
        "state_class": "measurement",
        "precision": 2,
    },
    {
        "key": "load_5",
        "name": "Load Average (5 min)",
        "oid": UCD_LOAD + ".2",
        "unit": None,
        "icon": "mdi:gauge",
        "device_class": None,
        "state_class": "measurement",
        "precision": 2,
    },
    {
        "key": "load_15",
        "name": "Load Average (15 min)",
        "oid": UCD_LOAD + ".3",
        "unit": None,
        "icon": "mdi:gauge",
        "device_class": None,
        "state_class": "measurement",
        "precision": 2,
    },
    {
        "key": "ram_usage_percent",
        "name": "RAM Usage",
        "oid": None,
        "computed": True,
        "unit": "%",
        "icon": "mdi:memory",
        "device_class": None,
        "state_class": "measurement",
    },
    {
        "key": "ram_available",
        "name": "RAM Available",
        "oid": None,
        "computed": True,
        "unit": UnitOfInformation.MEBIBYTES,
        "icon": "mdi:memory",
        "device_class": "data_size",
        "state_class": "measurement",
    },
    {
        "key": "swap_usage_percent",
        "name": "Swap Usage",
        "oid": None,
        "computed": True,
        "unit": "%",
        "icon": "mdi:swap-horizontal",
        "device_class": None,
        "state_class": "measurement",
    },
    {
        "key": "network_in_rate",
        "name": "Download Rate",
        "oid": None,
        "computed": True,
        "unit": UnitOfDataRate.MEGABITS_PER_SECOND,
        "icon": "mdi:download-network",
        "device_class": "data_rate",
        "state_class": "measurement",
        "precision": 2,
    },
    {
        "key": "network_out_rate",
        "name": "Upload Rate",
        "oid": None,
        "computed": True,
        "unit": UnitOfDataRate.MEGABITS_PER_SECOND,
        "icon": "mdi:upload-network",
        "device_class": "data_rate",
        "state_class": "measurement",
        "precision": 2,
    },
    {
        "key": "tcp_connections",
        "name": "Active TCP Connections",
        "oid": "1.3.6.1.2.1.6.9.0",
        "unit": None,
        "icon": "mdi:lan-connect",
        "device_class": None,
        "state_class": "measurement",
        "transform": "int",
        "precision": 0,
    },
    {
        "key": "last_boot",
        "name": "Last Boot",
        "oid": None,
        "computed": True,
        "unit": None,
        "icon": "mdi:restart",
        "device_class": "timestamp",
        "state_class": None,
        "entity_category": "diagnostic",
    },
    {
        "key": "firmware_version",
        "name": "Firmware Version",
        "oid": WD_OID_SW_VERSION,
        "unit": None,
        "icon": "mdi:package-variant",
        "device_class": None,
        "state_class": None,
        "transform": "string",
        "entity_category": "diagnostic",
    },
]
