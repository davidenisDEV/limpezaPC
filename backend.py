"""PC Clean-up 2.0 • local system operations."""

import ctypes
import hashlib
import json
import os
import stat
import subprocess
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path

import psutil

WINDOWS = os.name == "nt"
SYSTEM = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
WEEK = 7 * 86400


def size(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}"
        n /= 1024


def elevated():
    return WINDOWS and bool(ctypes.windll.shell32.IsUserAnAdmin())


def temp_root():
    # Never trust TEMP/TMP for cleanup, especially if redirected to Documents.
    return Path(os.environ["LOCALAPPDATA"]) / "Temp"


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & 1024
    )


def safe_root(root):
    if not root.is_absolute() or root.name.lower() != "temp" or ".." in root.parts:
        raise ValueError("Pasta temporária inválida.")
    if WINDOWS and (root.drive.startswith("\\\\") or elevated()):
        raise PermissionError(
            "Para limpar, abra a central sem privilégios administrativos e use um disco local."
        )
    for folder in (root, *root.parents):
        info = folder.lstat()
        if linked(info) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("Pasta redirecionada. Limpeza bloqueada.")


@dataclass(frozen=True)
class Candidate:
    name: str
    length: int
    modified: int
    created: int
    device: int
    inode: int


def inspect_temp(path, now):
    if path.suffix.lower() not in {".tmp", ".temp"}:
        return None
    s = path.lstat()
    if (
        not stat.S_ISREG(s.st_mode)
        or linked(s)
        or s.st_nlink != 1
        or now - max(s.st_mtime, s.st_ctime if WINDOWS else s.st_mtime) < WEEK
        or getattr(s, "st_file_attributes", 0) & 7
    ):
        return None
    return Candidate(
        path.name, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_dev, s.st_ino
    )


def discover(root, now=None):
    safe_root(root)
    now = time.time() if now is None else now
    files = []
    for path in root.iterdir():
        try:
            item = inspect_temp(path, now)
            if item:
                files.append(item)
        except OSError:
            continue
    return sorted(files, key=lambda item: -item.length)


def clean(root, selected):
    """Only delete exact snapshots reconfirmed by the user."""
    safe_root(root)
    count = total = skipped = 0
    for item in selected:
        try:
            path = root / item.name
            if (
                path.parent != root
                or path.name != item.name
                or ":" in item.name
                or inspect_temp(path, time.time()) != item
            ):
                skipped += 1
                continue
            path.unlink()
            count += 1
            total += item.length
        except OSError:
            skipped += 1
    return f"{count} excluídos ({size(total)}). {skipped} ignorados ou em uso."


def backup(source, target):
    source = source.resolve(strict=True)
    if not source.is_dir() or target.resolve().is_relative_to(source):
        raise ValueError("Escolha um destino fora da pasta de origem.")

    def fail(error):
        raise error

    skipped = 0
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED) as archive:
        for folder, dirs, files in os.walk(source, onerror=fail):
            base = Path(folder)
            safe = [n for n in dirs if not linked((base / n).lstat())]
            skipped += len(dirs) - len(safe)
            dirs[:] = safe
            for name in files:
                path = base / name
                info = path.lstat()
                if linked(info) or not stat.S_ISREG(info.st_mode):
                    skipped += 1
                    continue
                archive.write(path, path.relative_to(source))
    return f"Backup criado em {target}. Links e itens especiais ignorados: {skipped}."


def sha256(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def processes():
    rows = []
    for proc in psutil.process_iter():
        try:
            with proc.oneshot():
                rows.append(
                    (proc.name(), proc.pid, proc.memory_info().rss, proc.status())
                )
        except (psutil.Error, OSError):
            continue
    return sorted(rows, key=lambda row: -row[2])


def applications():
    import winreg

    rows = set()
    key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            try:
                with winreg.OpenKey(hive, key, 0, winreg.KEY_READ | view) as root:
                    for i in range(winreg.QueryInfoKey(root)[0]):
                        try:
                            with winreg.OpenKey(root, winreg.EnumKey(root, i)) as app:

                                def field(name, default=""):
                                    try:
                                        return winreg.QueryValueEx(app, name)[0]
                                    except OSError:
                                        return default

                                name = field("DisplayName")
                                if name and not field("SystemComponent", 0):
                                    rows.add(
                                        (
                                            str(name),
                                            int(field("EstimatedSize", 0)) * 1024,
                                            str(field("Publisher")),
                                            str(field("InstallDate")),
                                        )
                                    )
                        except (OSError, ValueError, TypeError):
                            continue
            except OSError:
                continue
    return sorted(rows, key=lambda row: -row[1])


STATUS = """
$state = Get-MpComputerStatus
$alerts = @(Get-MpThreat | Where-Object {$_.IsActive} | ForEach-Object {$_.ThreatName})
[pscustomobject]@{
    av=$state.AntivirusEnabled
    rt=$state.RealTimeProtectionEnabled
    version=$state.AntivirusSignatureVersion
    last=([string]$state.QuickScanEndTime)
    active=$alerts
} | ConvertTo-Json -Compress
"""


def defender(scan=False):
    command = "Start-MpScan -ScanType QuickScan" if scan else STATUS
    result = subprocess.run(
        [
            str(SYSTEM / "WindowsPowerShell/v1.0/powershell.exe"),
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; "
            + command,
        ],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=3600 if scan else 40,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if result.returncode:
        raise RuntimeError(
            "Defender indisponível ou sem permissão. Consulte Segurança do Windows.\n"
            + result.stderr[:300]
        )
    if scan:
        return "Comando de verificação concluído. Confira os resultados na Segurança do Windows."
    return describe(json.loads(result.stdout.lstrip("\ufeff")))


def describe(data):
    def state(key):
        return {True: "Ativa", False: "Inativa"}.get(data.get(key), "Indisponível")

    alerts = data.get("active")
    if not isinstance(alerts, list):
        raise TypeError("Sem dados válidos do Defender.")
    return (
        f"Proteção antivírus     {state('av')}\nTempo real     {state('rt')}\n"
        f"Assinaturas     {data.get('version') or '—'}\n"
        f"Última verificação rápida     {data.get('last') or '—'}\n\n"
        f"Ameaças ativas informadas pelo Defender     {len(alerts)}\n"
        + "\n".join(alerts[:8])
    )
