"""Interfaz gráfica principal de Diagnóstico Rápido - Jakso Suite."""

from __future__ import annotations

import os
import threading
import webbrowser
from pathlib import Path

import customtkinter as ctk

from diagnostics import (
    DIAGNOSTIC_ACTIONS,
    DiagnosticAction,
    generate_battery_report,
    get_downloads_dir,
    run_individual_diagnostic,
    run_inventory_window,
)

# Paleta oscura limpia con acentos sutiles
BG_MAIN = "#121417"
BG_CARD = "#1A1D23"
BG_BUTTON = "#232832"
BG_BUTTON_HOVER = "#2D3340"
ACCENT = "#3B82F6"
ACCENT_HOVER = "#2563EB"
ACCENT_SECONDARY = "#10B981"
ACCENT_SECONDARY_HOVER = "#059669"
TEXT_PRIMARY = "#F3F4F6"
TEXT_MUTED = "#9CA3AF"
BORDER_SUBTLE = "#2A2F3A"

STATUS_COLORS = {
    "ready": "#10B981",
    "running": "#F59E0B",
    "done": "#3B82F6",
    "error": "#EF4444",
}


class JaksoSuiteApp(ctk.CTk):
    """Ventana principal compacta para diagnósticos rápidos de soporte técnico."""

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Diagnóstico Rápido - Jakso Suite")
        self.geometry("420x620")
        self.minsize(390, 600)
        self.configure(fg_color=BG_MAIN)

        self._last_report_path: Path | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Encabezado
        header = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=12, border_width=1, border_color=BORDER_SUBTLE)
        header.grid(row=0, column=0, padx=16, pady=(16, 10), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        title_lbl = ctk.CTkLabel(
            header,
            text="Diagnóstico Rápido - Jakso Suite",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=TEXT_PRIMARY,
            anchor="w",
        )
        title_lbl.grid(row=0, column=0, padx=14, pady=(12, 2), sticky="w")

        status_row = ctk.CTkFrame(header, fg_color="transparent")
        status_row.grid(row=1, column=0, padx=14, pady=(0, 10), sticky="ew")

        self._status_dot = ctk.CTkLabel(
            status_row,
            text="●",
            font=ctk.CTkFont(size=12),
            text_color=STATUS_COLORS["ready"],
            width=14,
        )
        self._status_dot.pack(side="left")

        self._status_label = ctk.CTkLabel(
            status_row,
            text="Listo",
            font=ctk.CTkFont(size=12),
            text_color=TEXT_MUTED,
        )
        self._status_label.pack(side="left", padx=(4, 0))

        # Contenedor principal de acciones
        actions_frame = ctk.CTkFrame(
            self, fg_color=BG_CARD, corner_radius=12, border_width=1, border_color=BORDER_SUBTLE
        )
        actions_frame.grid(row=1, column=0, padx=16, pady=(0, 10), sticky="nsew")
        actions_frame.grid_columnconfigure(0, weight=1)

        section_lbl = ctk.CTkLabel(
            actions_frame,
            text="CONSULTAS INDIVIDUALES",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=TEXT_MUTED,
            anchor="w",
        )
        section_lbl.grid(row=0, column=0, padx=14, pady=(12, 6), sticky="w")

        for idx, action in enumerate(DIAGNOSTIC_ACTIONS, start=1):
            btn = ctk.CTkButton(
                actions_frame,
                text=action.label,
                height=36,
                corner_radius=8,
                fg_color=BG_BUTTON,
                hover_color=BG_BUTTON_HOVER,
                border_width=1,
                border_color=BORDER_SUBTLE,
                text_color=TEXT_PRIMARY,
                font=ctk.CTkFont(size=13),
                anchor="w",
                command=lambda a=action: self._on_individual_click(a),
            )
            btn.grid(row=idx, column=0, padx=14, pady=3, sticky="ew")

        # Separador sutil
        sep = ctk.CTkFrame(actions_frame, height=1, fg_color=BORDER_SUBTLE)
        sep.grid(row=len(DIAGNOSTIC_ACTIONS) + 1, column=0, padx=14, pady=(10, 8), sticky="ew")

        # Botón consolidado Inventario
        inv_btn = ctk.CTkButton(
            actions_frame,
            text="Inventario (Reporte completo en consola)",
            height=40,
            corner_radius=8,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._on_inventory_click,
        )
        inv_btn.grid(row=len(DIAGNOSTIC_ACTIONS) + 2, column=0, padx=14, pady=(2, 6), sticky="ew")

        # Botón Reporte de batería
        self._battery_btn = ctk.CTkButton(
            actions_frame,
            text="Reporte de batería (HTML en Descargas)",
            height=38,
            corner_radius=8,
            fg_color=ACCENT_SECONDARY,
            hover_color=ACCENT_SECONDARY_HOVER,
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._on_battery_click,
        )
        self._battery_btn.grid(row=len(DIAGNOSTIC_ACTIONS) + 3, column=0, padx=14, pady=(2, 12), sticky="ew")

        # Panel inferior para confirmación de reporte de batería
        self._report_panel = ctk.CTkFrame(
            self, fg_color=BG_CARD, corner_radius=10, border_width=1, border_color=BORDER_SUBTLE
        )
        self._report_panel.grid(row=2, column=0, padx=16, pady=(0, 14), sticky="ew")
        self._report_panel.grid_columnconfigure((0, 1), weight=1)

        self._report_msg = ctk.CTkLabel(
            self._report_panel,
            text="Sin reportes generados en esta sesión.",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_MUTED,
            anchor="w",
            wraplength=360,
        )
        self._report_msg.grid(row=0, column=0, columnspan=2, padx=12, pady=(8, 6), sticky="ew")

        self._open_file_btn = ctk.CTkButton(
            self._report_panel,
            text="Abrir reporte",
            height=28,
            corner_radius=6,
            fg_color=BG_BUTTON,
            hover_color=BG_BUTTON_HOVER,
            font=ctk.CTkFont(size=12),
            state="disabled",
            command=self._open_last_report,
        )
        self._open_file_btn.grid(row=1, column=0, padx=(12, 4), pady=(0, 10), sticky="ew")

        self._open_folder_btn = ctk.CTkButton(
            self._report_panel,
            text="Abrir Descargas",
            height=28,
            corner_radius=6,
            fg_color=BG_BUTTON,
            hover_color=BG_BUTTON_HOVER,
            font=ctk.CTkFont(size=12),
            command=self._open_downloads_folder,
        )
        self._open_folder_btn.grid(row=1, column=1, padx=(4, 12), pady=(0, 10), sticky="ew")

    def _set_status(self, state: str, text: str) -> None:
        self._status_dot.configure(text_color=STATUS_COLORS.get(state, STATUS_COLORS["ready"]))
        self._status_label.configure(text=text)

    def _on_individual_click(self, action: DiagnosticAction) -> None:
        self._set_status("running", f"Abriendo: {action.label}...")
        try:
            run_individual_diagnostic(action)
            self._set_status("done", f"Completado: {action.label}")
        except Exception as exc:
            self._set_status("error", f"Error: {exc}")

    def _on_inventory_click(self) -> None:
        self._set_status("running", "Abriendo inventario completo...")
        try:
            run_inventory_window()
            self._set_status("done", "Inventario abierto en PowerShell")
        except Exception as exc:
            self._set_status("error", f"Error: {exc}")

    def _on_battery_click(self) -> None:
        self._battery_btn.configure(state="disabled")
        self._set_status("running", "Generando reporte de batería...")

        def worker() -> None:
            success, path, msg = generate_battery_report()
            self.after(0, lambda: self._on_battery_finished(success, path, msg))

        threading.Thread(target=worker, daemon=True).start()

    def _on_battery_finished(self, success: bool, path: Path | None, msg: str) -> None:
        self._battery_btn.configure(state="normal")
        if success and path is not None:
            self._last_report_path = path
            self._set_status("done", "Reporte de batería generado")
            self._report_msg.configure(text=msg, text_color=ACCENT_SECONDARY)
            self._open_file_btn.configure(state="normal")
        else:
            self._set_status("error", "Error en reporte de batería")
            self._report_msg.configure(text=msg, text_color=STATUS_COLORS["error"])

    def _open_last_report(self) -> None:
        if self._last_report_path and self._last_report_path.exists():
            webbrowser.open(self._last_report_path.as_uri())

    def _open_downloads_folder(self) -> None:
        downloads = get_downloads_dir()
        downloads.mkdir(parents=True, exist_ok=True)
        os.startfile(str(downloads))
