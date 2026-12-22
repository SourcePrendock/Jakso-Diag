# Jakso Suite — Quick Diag Launcher

Utilidad de escritorio ligera para técnicos de soporte en Windows, diseñada para ejecutarse **sin privilegios de administrador** y abrir cada consulta en su propia ventana de PowerShell mostrando el comando ejecutado y su salida.

## Funcionalidades

- **Consultas individuales (ventana PowerShell independiente):**
  - Serial del equipo (`Win32_BIOS` con respaldo a `Get-CimInstance` / `Get-WmiObject`).
  - Modelo del equipo (`Win32_ComputerSystemProduct`).
  - Licencia Windows en BIOS (`OA3xOriginalProductKey`).
  - Licencia instalada en Windows (`slmgr.vbs -dli`).
  - Adaptadores y direcciones MAC (`Get-NetAdapter`).
- **Inventario consolidado:** Ejecuta serial, modelo, clave en BIOS, licencia instalada y MAC en una sola consola formateada con encabezado por bloque.
- **Reporte de batería:** Genera `battery-report.html` mediante `powercfg` en la carpeta `Descargas` del usuario actual.

## Compilación a ejecutable

```bash
pip install -r requirements.txt
pyinstaller --onefile --noconsole --name JaksoQuickDiag src/app.py
