"""Builder para compilar Diagnóstico Rápido - Jakso Suite en un único .exe."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent
    spec_file = root / "build.spec"

    if not spec_file.exists():
        print(f"[ERROR] No se encontró {spec_file}")
        return 1

    # Verificar que PyInstaller esté disponible en el entorno actual
    check = subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--version"],
        capture_output=True,
        text=True,
    )
    if check.returncode != 0:
        print("[ERROR] PyInstaller no está instalado en este entorno.")
        print("Instálalo con: pip install -r requirements.txt")
        return 1

    print(f"Usando PyInstaller {check.stdout.strip()} con {sys.executable}")

    # Limpiar compilaciones previas si existen
    for folder in ("build", "dist"):
        target = root / folder
        if target.exists():
            print(f"Limpiando carpeta {folder}/...")
            shutil.rmtree(target)

    print("Compilando ejecutable (--onefile --noconsole)...")
    result = subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm", str(spec_file)],
        cwd=str(root),
    )

    if result.returncode != 0:
        print("[ERROR] Falló la compilación.")
        return result.returncode

    exe_path = root / "dist" / "JaksoSuiteDiagnostico.exe"
    if exe_path.exists():
        size_mb = exe_path.stat().st_size / (1024 * 1024)
        print(f"\n[OK] Ejecutable generado: {exe_path} ({size_mb:.2f} MB)")
        return 0

    print("[ERROR] La compilación terminó pero no se encontró el .exe esperado.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
