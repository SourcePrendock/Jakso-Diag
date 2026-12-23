# Diagnóstico Rápido - Jakso Suite

Aplicación de escritorio ligera y portable para soporte técnico en Windows, sin requerir elevación de administrador.

## Estructura del proyecto

- `main.py`: Punto de entrada de la aplicación.
- `app.py`: Interfaz gráfica en CustomTkinter (tema oscuro, `420x560`).
- `diagnostics.py`: Lógica de comandos PowerShell (`-EncodedCommand` UTF-16LE + UTF-8), inventario consolidado y reporte de batería.
- `build.spec`: Especificación de PyInstaller para generar un único ejecutable (`--onefile --noconsole`).
- `requirements.txt`: Dependencias de Python.

## Ejecución en desarrollo

```powershell
pip install -r requirements.txt
python main.py
```

## Compilación a un único `.exe`

Usando el archivo `build.spec` (recomendado, incluye recursos de CustomTkinter):

```powershell
pyinstaller --clean build.spec
```

O directamente por línea de comandos:

```powershell
pyinstaller --onefile --noconsole --name JaksoSuiteDiagnostico --collect-all customtkinter main.py
```

El ejecutable final se generará en `dist\JaksoSuiteDiagnostico.exe`.

## Pruebas rápidas

1. Verificar que `python -m py_compile main.py app.py diagnostics.py` no arroje errores.
2. Ejecutar `python main.py` y comprobar que la ventana abre en `420x560` con estado `Listo`.
3. Probar cada botón individual y verificar que abre una ventana de PowerShell independiente mostrando el comando y su salida.
4. Probar **Inventario** y verificar que muestra las 5 secciones etiquetadas con soporte UTF-8 y pausa al final.
5. Probar **Reporte de batería** y verificar que genera `battery-report.html` (o con timestamp si ya existe) en `Descargas` y habilita el botón **Abrir reporte**.
