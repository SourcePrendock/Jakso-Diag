"""Módulo de comandos de diagnóstico en Windows sin requerir elevación."""

from __future__ import annotations

import base64
import datetime
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class DiagnosticAction:
    """Representa una acción de diagnóstico individual."""

    key: str
    label: str
    display_command: str
    ps_script: str


def _encode_ps_command(script: str) -> str:
    """Codifica un script PowerShell en Base64 UTF-16LE para -EncodedCommand."""
    return base64.b64encode(script.encode("utf-16-le")).decode("ascii")


def _wrap_ps_window(title: str, display_command: str, body_script: str) -> str:
    """Envuelve un script con cabecera UTF-8, título, comando visible y manejo de errores."""
    safe_title = title.replace("'", "''")
    safe_cmd = display_command.replace("'", "''")
    return f"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$Host.UI.RawUI.WindowTitle = '{safe_title}'
Clear-Host
Write-Host "============================================================" -ForegroundColor DarkCyan
Write-Host "  {safe_title}" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor DarkCyan
Write-Host ""
Write-Host "Comando ejecutado:" -ForegroundColor DarkGray
Write-Host "  {safe_cmd}" -ForegroundColor Yellow
Write-Host ""
Write-Host "Resultado:" -ForegroundColor DarkGray
Write-Host "------------------------------------------------------------" -ForegroundColor DarkGray
try {{
{body_script}
}} catch {{
    Write-Host "[ERROR] No se pudo completar la consulta: $($_.Exception.Message)" -ForegroundColor Red
}}
Write-Host ""
Write-Host "------------------------------------------------------------" -ForegroundColor DarkGray
Write-Host "Presiona Enter para cerrar o cierra esta ventana..." -ForegroundColor DarkGray
Read-Host | Out-Null
exit
""".strip()


DIAGNOSTIC_ACTIONS: list[DiagnosticAction] = [
    DiagnosticAction(
        key="serial",
        label="Ver serial del equipo",
        display_command="(Get-CimInstance -ClassName Win32_BIOS).SerialNumber",
        ps_script="""
    $serial = $null
    try {
        $serial = (Get-CimInstance -ClassName Win32_BIOS -ErrorAction Stop).SerialNumber
    } catch {
        $serial = (Get-WmiObject -Class Win32_BIOS -ErrorAction Stop).SerialNumber
    }
    if ([string]::IsNullOrWhiteSpace($serial)) {
        Write-Host "(No disponible / vacío)" -ForegroundColor DarkYellow
    } else {
        Write-Host $serial -ForegroundColor White
    }
""",
    ),
    DiagnosticAction(
        key="model",
        label="Ver el modelo del equipo",
        display_command="(Get-CimInstance -ClassName Win32_ComputerSystemProduct).Name",
        ps_script="""
    $model = $null
    try {
        $model = (Get-CimInstance -ClassName Win32_ComputerSystemProduct -ErrorAction Stop).Name
    } catch {
        $model = (Get-WmiObject -Class Win32_ComputerSystemProduct -ErrorAction Stop).Name
    }
    if ([string]::IsNullOrWhiteSpace($model)) {
        Write-Host "(No disponible / vacío)" -ForegroundColor DarkYellow
    } else {
        Write-Host $model -ForegroundColor White
    }
""",
    ),
    DiagnosticAction(
        key="bios_key",
        label="Ver licencia Windows BIOS",
        display_command="(Get-CimInstance -Query 'SELECT * FROM SoftwareLicensingService').OA3xOriginalProductKey",
        ps_script="""
    $key = $null
    try {
        $key = (Get-CimInstance -Query 'SELECT * FROM SoftwareLicensingService' -ErrorAction Stop).OA3xOriginalProductKey
    } catch {
        $key = (Get-WmiObject -Query 'SELECT * FROM SoftwareLicensingService' -ErrorAction Stop).OA3xOriginalProductKey
    }
    if ([string]::IsNullOrWhiteSpace($key)) {
        Write-Host "(Sin clave OEM inyectada en BIOS / OA3xOriginalProductKey vacía)" -ForegroundColor DarkYellow
    } else {
        Write-Host $key -ForegroundColor Green
    }
""",
    ),
    DiagnosticAction(
        key="installed_license",
        label="Ver licencia instalada Windows",
        display_command=r"cscript C:\Windows\System32\slmgr.vbs -dli",
        ps_script=r"""
    & cscript //Nologo C:\Windows\System32\slmgr.vbs -dli
""",
    ),
    DiagnosticAction(
        key="mac",
        label="Ver MAC del equipo",
        display_command="Get-NetAdapter | Select-Object Name, InterfaceDescription, Status, MacAddress, InterfaceType",
        ps_script="""
    $adapters = Get-NetAdapter -ErrorAction Stop | Select-Object Name, InterfaceDescription, Status, MacAddress, InterfaceType
    if ($null -eq $adapters -or @($adapters).Count -eq 0) {
        Write-Host "(No se encontraron adaptadores de red)" -ForegroundColor DarkYellow
    } else {
        $adapters | Format-Table -AutoSize | Out-String -Width 240 | Write-Host
    }
""",
    ),
]


def launch_powershell_script(script: str) -> subprocess.Popen:
    """Lanza una ventana independiente de PowerShell sin bloquear la GUI."""
    encoded = _encode_ps_command(script)
    creation_flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    return subprocess.Popen(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-NoExit",
            "-EncodedCommand",
            encoded,
        ],
        creationflags=creation_flags,
    )


def run_individual_diagnostic(action: DiagnosticAction) -> subprocess.Popen:
    """Abre una ventana de PowerShell para una acción individual."""
    full_script = _wrap_ps_window(
        title=f"Jakso Suite - {action.label}",
        display_command=action.display_command,
        body_script=action.ps_script,
    )
    return launch_powershell_script(full_script)


def run_inventory_window() -> subprocess.Popen:
    """Abre una única ventana de PowerShell con el inventario completo etiquetado."""
    script = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$Host.UI.RawUI.WindowTitle = 'Jakso Suite - Inventario Completo'
Clear-Host

function Write-Section($titulo, $comando) {
    Write-Host ""
    Write-Host "============================================================" -ForegroundColor DarkCyan
    Write-Host "  $titulo" -ForegroundColor Cyan
    Write-Host "  Comando: $comando" -ForegroundColor DarkGray
    Write-Host "============================================================" -ForegroundColor DarkCyan
}

Write-Host "INVENTARIO RAPIDO DE EQUIPO - JAKSO SUITE" -ForegroundColor White
Write-Host "Fecha: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor DarkGray

# 1. Serial del equipo (BIOS)
Write-Section "1. Serial del equipo (BIOS)" "(Get-CimInstance -ClassName Win32_BIOS).SerialNumber"
try {
    $serial = (Get-CimInstance -ClassName Win32_BIOS -ErrorAction Stop).SerialNumber
} catch {
    try { $serial = (Get-WmiObject -Class Win32_BIOS -ErrorAction Stop).SerialNumber } catch { $serial = $null }
}
if ([string]::IsNullOrWhiteSpace($serial)) {
    Write-Host "(No disponible)" -ForegroundColor DarkYellow
} else {
    Write-Host $serial -ForegroundColor White
}

# 2. Modelo del equipo
Write-Section "2. Modelo del equipo" "(Get-CimInstance -ClassName Win32_ComputerSystemProduct).Name"
try {
    $model = (Get-CimInstance -ClassName Win32_ComputerSystemProduct -ErrorAction Stop).Name
} catch {
    try { $model = (Get-WmiObject -Class Win32_ComputerSystemProduct -ErrorAction Stop).Name } catch { $model = $null }
}
if ([string]::IsNullOrWhiteSpace($model)) {
    Write-Host "(No disponible)" -ForegroundColor DarkYellow
} else {
    Write-Host $model -ForegroundColor White
}

# 3. SerialKey en BIOS
Write-Section "3. SerialKey en BIOS (OA3xOriginalProductKey)" "(Get-CimInstance -Query 'SELECT * FROM SoftwareLicensingService').OA3xOriginalProductKey"
try {
    $biosKey = (Get-CimInstance -Query 'SELECT * FROM SoftwareLicensingService' -ErrorAction Stop).OA3xOriginalProductKey
} catch {
    try { $biosKey = (Get-WmiObject -Query 'SELECT * FROM SoftwareLicensingService' -ErrorAction Stop).OA3xOriginalProductKey } catch { $biosKey = $null }
}
if ([string]::IsNullOrWhiteSpace($biosKey)) {
    Write-Host "(Sin clave OEM inyectada en BIOS)" -ForegroundColor DarkYellow
} else {
    Write-Host $biosKey -ForegroundColor Green
}

# 4. SerialKey / licencia instalada
Write-Section "4. SerialKey / licencia instalada (slmgr.vbs -dli)" "cscript C:\Windows\System32\slmgr.vbs -dli"
try {
    & cscript //Nologo C:\Windows\System32\slmgr.vbs -dli
} catch {
    Write-Host "[ERROR] $($_.Exception.Message)" -ForegroundColor Red
}

# 5. MAC del equipo
Write-Section "5. MAC del equipo (Get-NetAdapter)" "Get-NetAdapter | Select-Object Name, InterfaceDescription, Status, MacAddress, InterfaceType"
try {
    $adapters = Get-NetAdapter -ErrorAction Stop | Select-Object Name, InterfaceDescription, Status, MacAddress, InterfaceType
    if ($null -eq $adapters -or @($adapters).Count -eq 0) {
        Write-Host "(No se encontraron adaptadores de red)" -ForegroundColor DarkYellow
    } else {
        $adapters | Format-Table -AutoSize | Out-String -Width 240 | Write-Host
    }
} catch {
    Write-Host "[ERROR] $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "============================================================" -ForegroundColor DarkCyan
Write-Host "Fin del inventario. Puedes copiar el texto o presionar Enter para cerrar." -ForegroundColor DarkGray
Read-Host | Out-Null
exit
""".strip()
    return launch_powershell_script(script)


def get_downloads_dir() -> Path:
    """Obtiene la carpeta Descargas del usuario actual."""
    return Path(os.path.expanduser("~")) / "Downloads"


def generate_battery_report(
    on_complete: Callable[[bool, Path | None, str], None] | None = None,
) -> tuple[bool, Path | None, str]:
    """Genera el reporte de batería en Descargas usando powercfg /batteryreport."""
    downloads_dir = get_downloads_dir()
    downloads_dir.mkdir(parents=True, exist_ok=True)

    target_path = downloads_dir / "battery-report.html"
    if target_path.exists():
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        target_path = downloads_dir / f"battery-report_{timestamp}.html"

    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        result = subprocess.run(
            ["powercfg", "/batteryreport", "/output", str(target_path)],
            capture_output=True,
            text=True,
            creationflags=creation_flags,
            timeout=30,
        )
        if result.returncode == 0 and target_path.exists():
            msg = f"Reporte generado: {target_path.name}"
            if on_complete:
                on_complete(True, target_path, msg)
            return True, target_path, msg

        err_detail = (result.stderr or result.stdout or "").strip()
        if not err_detail:
            err_detail = f"powercfg devolvió código {result.returncode}."
        msg = f"No se pudo generar el reporte: {err_detail}"
        if on_complete:
            on_complete(False, None, msg)
        return False, None, msg
    except Exception as exc:
        msg = f"Error al ejecutar powercfg: {exc}"
        if on_complete:
            on_complete(False, None, msg)
        return False, None, msg
