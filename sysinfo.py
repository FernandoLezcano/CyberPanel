"""
sysinfo.py — System information collection for CyberPanel.

Gathers: hostname, serial number, IP, OS version, uptime,
RAM/disk stats, CPU and GPU names, and a performance score.

Hardware queries (serial, CPU name, GPU name) are cached after the
first call because they never change while the system is running.
"""

import platform
import socket
import subprocess
import time
from datetime import timedelta

import psutil


# ── Formatting helpers ────────────────────────────────────────────────────────

def human_bytes(n: int) -> str:
    """Returns a byte count as a human-readable string, e.g. '8.4 GB'."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def format_uptime(boot_time: float) -> str:
    """
    Converts a boot timestamp to an elapsed time string.

    Example: 3d 14h 22m 05s
    """
    elapsed = int(time.time() - boot_time)
    td = timedelta(seconds=elapsed)
    d = td.days
    h, rem = divmod(td.seconds, 3600)
    m, s   = divmod(rem, 60)
    if d:
        return f"{d}d {h:02d}h {m:02d}m {s:02d}s"
    return f"{h:02d}h {m:02d}m {s:02d}s"


def perf_status(score: int) -> tuple[str, str]:
    """
    Maps a 0-100 performance score to a status label and its display color.

    Score is based on free RAM (60 %) and free disk (40 %).
    Higher score = more resources available = better performance.
    """
    if score >= 65:
        return "● OPTIMAL",  "#00ff9f"
    elif score >= 35:
        return "◉ NOMINAL",  "#ffd700"
    else:
        return "⚠ CRITICAL", "#ff3333"


# ── Low-level helpers ─────────────────────────────────────────────────────────

def _best_gpu() -> str:
    """
    Returns the name of the primary physical GPU.

    Queries all video controllers and picks the one with the most adapter
    RAM, skipping known virtual/software adapters (Parsec, VMware, VirtualBox,
    Microsoft Basic, etc.) that would otherwise appear first.
    """
    skip_keywords = ("parsec", "vmware", "virtualbox", "microsoft basic",
                     "remote desktop", "hyper-v", "indirect")
    cmd = (
        "Get-CimInstance -ClassName Win32_VideoController "
        "| Select-Object Name, AdapterRAM "
        "| ConvertTo-Csv -NoTypeInformation"
    )
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive",
             "-WindowStyle", "Hidden", "-Command", cmd],
            capture_output=True, text=True, timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        best_name, best_ram = "", -1
        for line in r.stdout.splitlines()[1:]:   # skip CSV header
            parts = [p.strip('"') for p in line.split('","')]
            if len(parts) < 2:
                continue
            name = parts[0].strip()
            if any(k in name.lower() for k in skip_keywords):
                continue
            try:
                ram = int(parts[1]) if parts[1] else 0
            except ValueError:
                ram = 0
            if ram > best_ram:
                best_ram, best_name = ram, name
        return best_name if best_name else "N/A"
    except Exception:
        pass
    return "N/A"


def _cim(wmi_class: str, field: str) -> str:
    """
    Queries a WMI class via PowerShell Get-CimInstance.

    Replaces the old wmic approach, which is deprecated and partially
    removed in Windows 11. Get-CimInstance is available on all
    supported Windows versions.

    Example: _cim("Win32_BIOS", "SerialNumber") → "DMC1234567"
    """
    cmd = (
        f"(Get-CimInstance -ClassName {wmi_class} "
        f"| Select-Object -First 1 -ExpandProperty {field})"
    )
    try:
        r = subprocess.run(
            [
                "powershell", "-NoProfile", "-NonInteractive",
                "-WindowStyle", "Hidden", "-Command", cmd,
            ],
            capture_output=True, text=True, timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        val = r.stdout.strip()
        if val and val.lower() not in ("", "none", "null", "to be filled by o.e.m."):
            return val
    except Exception:
        pass
    return "N/A"


# ── Main class ────────────────────────────────────────────────────────────────

class SystemInfo:
    """
    Collects and (where appropriate) caches system metrics.

    Mutable values (RAM, disk, uptime) are re-read on every collect() call.
    Static values (CPU name, GPU, serial) are cached after the first query.
    """

    def __init__(self):
        self._cache: dict[str, str] = {}

    def _once(self, key: str, fn) -> str:
        """Returns cached value for *key*, computing it via *fn* on first call."""
        if key not in self._cache:
            self._cache[key] = fn()
        return self._cache[key]

    def collect(self) -> dict:
        """
        Returns a fresh snapshot of all system metrics as a plain dict.
        Called every few seconds by the UI refresh loop.
        """
        vm   = psutil.virtual_memory()
        disk = psutil.disk_usage("C:\\")

        ram_free_pct  = vm.available / vm.total * 100
        disk_free_pct = disk.free    / disk.total * 100
        # RAM has more immediate impact on perceived performance.
        perf = int(ram_free_pct * 0.6 + disk_free_pct * 0.4)

        return {
            "hostname":    socket.gethostname(),
            "serial":      self._once("serial",  lambda: _cim("Win32_BIOS", "SerialNumber")),
            "ip":          self._get_ip(),
            "os":          self._once("os",      self._get_os),
            "boot_time":   psutil.boot_time(),
            "ram_free":    vm.available,
            "ram_total":   vm.total,
            "ram_pct":     vm.percent,          # percentage *used*
            "disk_free":   disk.free,
            "disk_total":  disk.total,
            "disk_pct":    disk.percent,        # percentage *used*
            "perf":        perf,
            "cpu":         self._once("cpu",    lambda: _cim("Win32_Processor", "Name")),
            "cpu_cores":   f"{psutil.cpu_count(logical=False)}C / {psutil.cpu_count()}T",
            "gpu":         self._once("gpu",    _best_gpu),
            "ram_label":   f"{vm.total / (1024**3):.0f} GB",
        }

    @staticmethod
    def _get_ip() -> str:
        """Returns the local LAN IP by probing an external address (no packet sent)."""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            try:
                return socket.gethostbyname(socket.gethostname())
            except Exception:
                return "127.0.0.1"

    def _get_os(self) -> str:
        cap = _cim("Win32_OperatingSystem", "Caption")
        return cap if cap != "N/A" else f"{platform.system()} {platform.release()}"
