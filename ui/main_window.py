def on_launch_browser_click():
    print("DEBUG: The button was clicked! The UI is alive.") # <--- ADD THIS LINE
    # ... rest of the code ...
"""
ui/main_window.py
─────────────────
Top-level CustomTkinter application window.

Layout:
  ┌──────────────┬──────────────────────────────────────────┐
  │  Sidebar     │  Content area (one section visible at a  │
  │  (nav + status) │  time, switched via sidebar buttons)  │
  └──────────────┴──────────────────────────────────────────┘

Four content sections:
  1. Import Data     — Excel/CSV upload, column selector, data preview
  2. Compose Message — Message text, media attachment, live preview
  3. Campaign Settings — Delays, batch config, browser, control buttons
  4. Live Monitor    — Real-time stats, progress bar, scrolling log console

Thread safety:
  All background threads (data loading, browser launch, campaign) push
  typed tuples onto self._log_queue.  _poll_queue() consumes that queue
  every 100 ms from the GUI thread, keeping all widget updates safe.
"""

import os
import queue
import threading
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

from core.campaign_manager import CampaignManager
from core.data_handler import DataHandler


# ─────────────────────────────────────────────────────────────────────────────
# Module-level widget helpers (keep the class methods concise)
# ─────────────────────────────────────────────────────────────────────────────

def _card(parent: ctk.CTkBaseClass, row: int, pady_b: int = 15) -> ctk.CTkFrame:
    """Create and grid a rounded card frame; return it for further population."""
    c = ctk.CTkFrame(parent, corner_radius=12)
    c.grid(row=row, column=0, sticky="ew", pady=(0, pady_b))
    c.grid_columnconfigure(0, weight=1)
    return c


def _section_title(parent, row: int, title: str, subtitle: str = "") -> None:
    """Render a large section heading and an optional muted subtitle."""
    ctk.CTkLabel(
        parent, text=title,
        font=ctk.CTkFont(size=22, weight="bold"),
    ).grid(row=row, column=0, sticky="w", pady=(0, 3))
    if subtitle:
        ctk.CTkLabel(
            parent, text=subtitle,
            font=ctk.CTkFont(size=12), text_color="gray",
        ).grid(row=row + 1, column=0, sticky="w", pady=(0, 18))


# ─────────────────────────────────────────────────────────────────────────────
# Main Window
# ─────────────────────────────────────────────────────────────────────────────

class MainWindow(ctk.CTk):
    """Application root window — owns all state and child widgets."""

    # Brand / semantic colours
    WA_GREEN = "#25D366"
    WA_DARK  = "#1db954"
    RED      = "#e74c3c"
    ORANGE   = "#f39c12"

    def __init__(self) -> None:
        super().__init__()

        # ── Window chrome ─────────────────────────────────────────────────
        self.title("WhatsApp Bulk Messenger Pro")
        self.geometry("1300x810")
        self.minsize(1060, 680)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # ── App-level state ───────────────────────────────────────────────
        self._data_handler = DataHandler()
        self._campaign_mgr = CampaignManager()
        self._log_queue: queue.Queue = queue.Queue()
        self._df         = None        # pandas DataFrame after loading
        self._attachment: str | None = None  # absolute path to media file

        # ── Build UI, start queue polling ─────────────────────────────────
        self._configure_root_grid()
        self._build_sidebar()
        self._build_content_area()
        self._show_frame("import")
        self._poll_queue()             # begins the 100 ms polling loop

    # ══════════════════════════════════════════════════════════════════════════
    # Root layout
    # ══════════════════════════════════════════════════════════════════════════

    def _configure_root_grid(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

    # ══════════════════════════════════════════════════════════════════════════
    # Sidebar
    # ══════════════════════════════════════════════════════════════════════════

    def _build_sidebar(self) -> None:
        sb = ctk.CTkFrame(self, width=218, corner_radius=0)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)           # honour fixed width
        sb.grid_rowconfigure(7, weight=1)  # push version label to the bottom

        # Logo / app name
        ctk.CTkLabel(
            sb, text="📱 WA Bulk\nMessenger Pro",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self.WA_GREEN,
        ).grid(row=0, column=0, padx=20, pady=(28, 18))

        # Thin divider
        ctk.CTkFrame(sb, height=1, fg_color="gray30").grid(
            row=1, column=0, sticky="ew", padx=14, pady=(0, 8))

        # Navigation buttons
        nav = [
            ("📂  Import Data",       "import"),
            ("✏️  Compose Message",   "compose"),
            ("⚙️  Campaign Settings", "settings"),
            ("📊  Live Monitor",      "monitor"),
        ]
        self._nav_btns: dict[str, ctk.CTkButton] = {}
        for i, (label, key) in enumerate(nav, start=2):
            b = ctk.CTkButton(
                sb, text=label, width=184, height=42,
                corner_radius=8, anchor="w",
                fg_color="transparent",
                text_color=("gray80", "gray80"),
                hover_color=("gray25", "gray25"),
                font=ctk.CTkFont(size=13),
                command=lambda k=key: self._show_frame(k),
            )
            b.grid(row=i, column=0, padx=15, pady=3)
            self._nav_btns[key] = b

        # Status pill (Idle / Running / Paused / Stopped / Completed)
        self._status_lbl = ctk.CTkLabel(
            sb, text="● Idle",
            font=ctk.CTkFont(size=12), text_color="gray",
        )
        self._status_lbl.grid(row=8, column=0, padx=20, pady=8)

        ctk.CTkLabel(
            sb, text="v1.0.0 · WA Bulk Messenger",
            font=ctk.CTkFont(size=9), text_color="gray40",
        ).grid(row=9, column=0, padx=20, pady=(0, 20))

    # ══════════════════════════════════════════════════════════════════════════
    # Content area container + frame switching
    # ══════════════════════════════════════════════════════════════════════════

    def _build_content_area(self) -> None:
        self._content = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self._content.grid(row=0, column=1, sticky="nsew")
        self._content.grid_columnconfigure(0, weight=1)
        self._content.grid_rowconfigure(0, weight=1)

        self._frames: dict = {
            "import":   self._build_import_frame(),
            "compose":  self._build_compose_frame(),
            "settings": self._build_settings_frame(),
            "monitor":  self._build_monitor_frame(),
        }

    def _show_frame(self, name: str) -> None:
        """Hide all content frames, show the named one, highlight its nav btn."""
        for f in self._frames.values():
            f.grid_forget()
        self._frames[name].grid(row=0, column=0, sticky="nsew", padx=25, pady=20)

        for key, btn in self._nav_btns.items():
            if key == name:
                btn.configure(fg_color=self.WA_GREEN, text_color="white",
                              hover_color=self.WA_DARK)
            else:
                btn.configure(fg_color="transparent",
                              text_color=("gray80", "gray80"),
                              hover_color=("gray25", "gray25"))

    # ══════════════════════════════════════════════════════════════════════════
    # SECTION 1 — IMPORT DATA
    # ══════════════════════════════════════════════════════════════════════════

    def _build_import_frame(self) -> ctk.CTkScrollableFrame:
        sf = ctk.CTkScrollableFrame(self._content, fg_color="transparent")
        sf.grid_columnconfigure(0, weight=1)

        _section_title(
            sf, 0,
            "📂  Import Phone Numbers",
            "Upload an Excel (.xlsx / .xls) or CSV file. "
            "Handles hundreds of thousands of rows efficiently.",
        )

        # ── Upload card ────────────────────────────────────────────────────
        uc = _card(sf, 2)

        ctk.CTkLabel(uc, text="📊  Data File",
            font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, padx=20, pady=(14, 3), sticky="w")

        self._file_var = ctk.StringVar(value="No file selected.")
        ctk.CTkLabel(uc, textvariable=self._file_var,
            font=ctk.CTkFont(size=11), text_color="gray").grid(
            row=1, column=0, padx=20, sticky="w")

        btn_row = ctk.CTkFrame(uc, fg_color="transparent")
        btn_row.grid(row=2, column=0, padx=20, pady=(10, 6), sticky="w")

        ctk.CTkButton(btn_row, text="Browse File", width=120, height=36,
            fg_color=self.WA_GREEN, hover_color=self.WA_DARK,
            command=self._browse_file).grid(row=0, column=0, padx=(0, 8))
        ctk.CTkButton(btn_row, text="Load & Parse", width=120, height=36,
            command=self._load_data).grid(row=0, column=1, padx=(0, 8))
        ctk.CTkButton(btn_row, text="Clear", width=80, height=36,
            fg_color=self.RED, hover_color="#c0392b",
            command=self._clear_data).grid(row=0, column=2)

        col_row = ctk.CTkFrame(uc, fg_color="transparent")
        col_row.grid(row=3, column=0, padx=20, pady=(4, 14), sticky="w")
        ctk.CTkLabel(col_row, text="Phone Number Column:",
            font=ctk.CTkFont(size=12)).grid(row=0, column=0, padx=(0, 10))
        self._col_var  = ctk.StringVar(value="— load a file first —")
        self._col_menu = ctk.CTkOptionMenu(col_row, variable=self._col_var,
            values=["— load a file first —"], width=240)
        self._col_menu.grid(row=0, column=1)

        # ── Dataset statistics ─────────────────────────────────────────────
        sc = _card(sf, 3)
        sc.grid_columnconfigure((0, 1, 2, 3), weight=1)
        ctk.CTkLabel(sc, text="Dataset Statistics",
            font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, columnspan=4, padx=20, pady=(12, 6), sticky="w")

        self._stat_vars: dict[str, ctk.StringVar] = {}
        for i, (label, key, color) in enumerate([
            ("Total Records",   "total",   "#3498db"),
            ("Valid Numbers",   "valid",   self.WA_GREEN),
            ("Duplicates",      "dupes",   self.ORANGE),
            ("Invalid Entries", "invalid", self.RED),
        ]):
            sv = ctk.StringVar(value="0")
            self._stat_vars[key] = sv
            sub = ctk.CTkFrame(sc, corner_radius=8)
            sub.grid(row=1, column=i, padx=8, pady=(0, 14), sticky="ew")
            sub.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(sub, textvariable=sv,
                font=ctk.CTkFont(size=26, weight="bold"), text_color=color
            ).grid(row=0, column=0, pady=(10, 1))
            ctk.CTkLabel(sub, text=label,
                font=ctk.CTkFont(size=10), text_color="gray"
            ).grid(row=1, column=0, pady=(0, 10))

        # ── Data preview ───────────────────────────────────────────────────
        pv = _card(sf, 4, pady_b=0)
        pv.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(pv, text="Data Preview  (first 50 rows)",
            font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, padx=20, pady=(12, 6), sticky="w")
        self._preview_box = ctk.CTkTextbox(
            pv, height=240, font=ctk.CTkFont(family="Courier New", size=11))
        self._preview_box.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="ew")
        self._preview_box.insert("end", "No data loaded yet.")
        self._preview_box.configure(state="disabled")

        return sf

    # ══════════════════════════════════════════════════════════════════════════
    # SECTION 2 — COMPOSE MESSAGE
    # ══════════════════════════════════════════════════════════════════════════

    def _build_compose_frame(self) -> ctk.CTkScrollableFrame:
        sf = ctk.CTkScrollableFrame(self._content, fg_color="transparent")
        sf.grid_columnconfigure(0, weight=1)

        _section_title(
            sf, 0,
            "✏️  Compose Message",
            "Write your message or caption. Use {column_name} as a personalisation "
            "placeholder — e.g. 'Hi {name}, here is your exclusive offer!'",
        )

        # ── Message composition card ───────────────────────────────────────
        mc = _card(sf, 2)
        mc.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(mc, fg_color="transparent")
        top.grid(row=0, column=0, padx=20, pady=(14, 4), sticky="ew")
        top.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(top, text="Message / Caption",
            font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=0, sticky="w")
        self._char_var = ctk.StringVar(value="0 characters")
        ctk.CTkLabel(top, textvariable=self._char_var,
            font=ctk.CTkFont(size=11), text_color="gray").grid(row=0, column=1, sticky="e")

        self._msg_box = ctk.CTkTextbox(mc, height=180, font=ctk.CTkFont(size=13))
        self._msg_box.grid(row=1, column=0, padx=12, pady=(2, 4), sticky="ew")
        self._msg_box.bind("<KeyRelease>", self._on_msg_key)

        ctk.CTkLabel(mc,
            text="💡 Tip: Placeholders are matched to column names. "
                 "Example: {name}  {phone}  {company}  {city}",
            font=ctk.CTkFont(size=11), text_color="gray",
        ).grid(row=2, column=0, padx=20, pady=(2, 14), sticky="w")

        # ── Attachment card ────────────────────────────────────────────────
        ac = _card(sf, 3)
        ctk.CTkLabel(ac, text="📎  Media Attachment  (optional)",
            font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, padx=20, pady=(14, 3), sticky="w")
        ctk.CTkLabel(ac,
            text="Attach an image, video, or document to send alongside the message.",
            font=ctk.CTkFont(size=11), text_color="gray").grid(
            row=1, column=0, padx=20, sticky="w")

        ab = ctk.CTkFrame(ac, fg_color="transparent")
        ab.grid(row=2, column=0, padx=20, pady=(8, 6), sticky="w")
        ctk.CTkButton(ab, text="📎  Browse Media", width=150, height=36,
            command=self._browse_attachment).grid(row=0, column=0, padx=(0, 8))
        ctk.CTkButton(ab, text="✕  Clear", width=100, height=36,
            fg_color=self.RED, hover_color="#c0392b",
            command=self._clear_attachment).grid(row=0, column=1)

        self._attach_lbl = ctk.CTkLabel(ac,
            text="No attachment selected.",
            font=ctk.CTkFont(size=11), text_color="gray")
        self._attach_lbl.grid(row=3, column=0, padx=20, pady=(2, 14), sticky="w")

        # ── Message preview card ───────────────────────────────────────────
        pvc = _card(sf, 4, pady_b=0)
        pvc.grid_columnconfigure(0, weight=1)
        ph = ctk.CTkFrame(pvc, fg_color="transparent")
        ph.grid(row=0, column=0, padx=20, pady=(12, 4), sticky="ew")
        ph.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(ph, text="Message Preview",
            font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(ph, text="↻  Refresh", width=90, height=28,
            command=self._refresh_preview).grid(row=0, column=1)
        self._preview_msg = ctk.CTkTextbox(pvc, height=100,
            font=ctk.CTkFont(size=12), state="disabled")
        self._preview_msg.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="ew")

        return sf

    # ══════════════════════════════════════════════════════════════════════════
    # SECTION 3 — CAMPAIGN SETTINGS
    # ══════════════════════════════════════════════════════════════════════════

    def _build_settings_frame(self) -> ctk.CTkScrollableFrame:
        sf = ctk.CTkScrollableFrame(self._content, fg_color="transparent")
        sf.grid_columnconfigure(0, weight=1)

        _section_title(
            sf, 0,
            "⚙️  Campaign Settings",
            "Configure timing, batch behaviour, and browser options, "
            "then launch the browser and start your campaign.",
        )

        # ── Delay / throttling card ────────────────────────────────────────
        dc = _card(sf, 2)
        ctk.CTkLabel(dc, text="⏱  Message Throttling & Delay",
            font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, columnspan=3, padx=20, pady=(14, 4), sticky="w")
        ctk.CTkLabel(dc,
            text="Actual delay = base_delay ± random(variance).  "
                 "Minimum is clamped to 3 s to reduce WhatsApp ban risk.",
            font=ctk.CTkFont(size=11), text_color="gray").grid(
            row=1, column=0, columnspan=3, padx=20, pady=(0, 8), sticky="w")

        for r, (lbl, dflt, attr, hint) in enumerate([
            ("Base Delay (seconds):",          "15",  "_delay_var",       "Recommended ≥ 10 s"),
            ("Random Variance (± seconds):",   "5",   "_variance_var",    "Adds human-like randomness"),
            ("Batch Size (# messages):",       "50",  "_batch_var",       "Messages before a long break"),
            ("Batch Break Duration (seconds):","60",  "_batch_pause_var", "Duration of the inter-batch pause"),
        ], start=2):
            self._setting_row(dc, r, lbl, dflt, attr, hint)

        # ── Range card ─────────────────────────────────────────────────────
        rc = _card(sf, 3)
        ctk.CTkLabel(rc, text="📋  Row Range",
            font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, columnspan=3, padx=20, pady=(14, 4), sticky="w")
        ctk.CTkLabel(rc,
            text="Process only a slice of your dataset — useful for resuming a partial run.",
            font=ctk.CTkFont(size=11), text_color="gray").grid(
            row=1, column=0, columnspan=3, padx=20, pady=(0, 8), sticky="w")
        self._setting_row(rc, 2, "Start Index (0-based):", "0",  "_start_idx_var", "0 = first row")
        self._setting_row(rc, 3, "End Index (-1 = all):",  "-1", "_end_idx_var",   "-1 = process all rows")

        # ── Browser / WhatsApp card ────────────────────────────────────────
        bc = _card(sf, 4)
        ctk.CTkLabel(bc, text="🌐  Browser & WhatsApp Settings",
            font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, columnspan=3, padx=20, pady=(14, 8), sticky="w")

        # Chrome profile path
        pr = ctk.CTkFrame(bc, fg_color="transparent")
        pr.grid(row=1, column=0, padx=20, pady=(0, 6), sticky="w")
        ctk.CTkLabel(pr, text="Chrome Profile Path:", width=200, anchor="w").grid(
            row=0, column=0)
        self._profile_var = ctk.StringVar(value="./chrome_profile")
        ctk.CTkEntry(pr, textvariable=self._profile_var, width=290).grid(
            row=0, column=1, padx=8)
        ctk.CTkButton(pr, text="Browse", width=80, height=30,
            command=self._browse_profile).grid(row=0, column=2)

        # Country code
        ccr = ctk.CTkFrame(bc, fg_color="transparent")
        ccr.grid(row=2, column=0, padx=20, pady=(0, 6), sticky="w")
        ctk.CTkLabel(ccr, text="Default Country Code:", width=200, anchor="w").grid(
            row=0, column=0)
        self._cc_var = ctk.StringVar(value="92")
        ctk.CTkEntry(ccr, textvariable=self._cc_var, width=100).grid(
            row=0, column=1, padx=8)
        ctk.CTkLabel(ccr,
            text="92 = Pakistan   91 = India   1 = USA / Canada",
            font=ctk.CTkFont(size=11), text_color="gray").grid(row=0, column=2)

        # Headless toggle
        self._headless_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(bc,
            text="Run Chrome in headless (invisible) mode  "
                 "⚠  NOT recommended — WhatsApp often blocks headless sessions.",
            variable=self._headless_var).grid(
            row=3, column=0, padx=20, pady=(2, 14), sticky="w")

        # ── Campaign control card ──────────────────────────────────────────
        cc = _card(sf, 5, pady_b=0)
        ctk.CTkLabel(cc, text="🚀  Campaign Control",
            font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, columnspan=4, padx=20, pady=(14, 8), sticky="w")

        ctrl = ctk.CTkFrame(cc, fg_color="transparent")
        ctrl.grid(row=1, column=0, padx=20, pady=(0, 16), sticky="w")

        ctk.CTkButton(ctrl, text="🌐  Launch Browser & Login",
            command=self._launch_browser, height=46, width=230,
            font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, padx=(0, 10))

        self._start_btn = ctk.CTkButton(ctrl, text="▶  Start Campaign",
            command=self._start_campaign, height=46, width=185,
            fg_color=self.WA_GREEN, hover_color=self.WA_DARK,
            font=ctk.CTkFont(size=13, weight="bold"))
        self._start_btn.grid(row=0, column=1, padx=(0, 10))

        self._pause_btn = ctk.CTkButton(ctrl, text="⏸  Pause",
            command=self._pause_campaign, height=46, width=135,
            fg_color=self.ORANGE, hover_color="#d68910",
            font=ctk.CTkFont(size=13, weight="bold"), state="disabled")
        self._pause_btn.grid(row=0, column=2, padx=(0, 10))

        self._stop_btn = ctk.CTkButton(ctrl, text="⏹  Stop",
            command=self._stop_campaign, height=46, width=120,
            fg_color=self.RED, hover_color="#c0392b",
            font=ctk.CTkFont(size=13, weight="bold"), state="disabled")
        self._stop_btn.grid(row=0, column=3)

        return sf

    def _setting_row(
        self, parent, row: int,
        label: str, default: str, attr: str, hint: str = "",
    ) -> None:
        """Create a single label + entry pair and store its StringVar."""
        ctk.CTkLabel(parent, text=label, width=255, anchor="w").grid(
            row=row, column=0, padx=20, pady=5, sticky="w")
        sv = ctk.StringVar(value=default)
        setattr(self, attr, sv)
        ctk.CTkEntry(parent, textvariable=sv, width=110).grid(
            row=row, column=1, padx=10, pady=5, sticky="w")
        if hint:
            ctk.CTkLabel(parent, text=hint,
                font=ctk.CTkFont(size=10), text_color="gray").grid(
                row=row, column=2, padx=8, pady=5, sticky="w")

    # ══════════════════════════════════════════════════════════════════════════
    # SECTION 4 — LIVE MONITOR
    # ══════════════════════════════════════════════════════════════════════════

    def _build_monitor_frame(self) -> ctk.CTkFrame:
        # Use a plain (non-scrollable) CTkFrame so the log box
        # can expand to fill all remaining vertical space (row 3 weight=1).
        mf = ctk.CTkFrame(self._content, fg_color="transparent")
        mf.grid_columnconfigure(0, weight=1)
        mf.grid_rowconfigure(3, weight=1)

        _section_title(mf, 0, "📊  Live Campaign Monitor", "")

        # ── Four stat counters ─────────────────────────────────────────────
        sr = ctk.CTkFrame(mf, fg_color="transparent")
        sr.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        sr.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self._mon_vars: dict[str, ctk.StringVar] = {}
        for i, (label, key, color) in enumerate([
            ("✅  Sent",      "sent",    self.WA_GREEN),
            ("❌  Failed",    "failed",  self.RED),
            ("⏭  Skipped",  "skipped", self.ORANGE),
            ("⏳  Remaining", "remain",  "#3498db"),
        ]):
            sv = ctk.StringVar(value="0")
            self._mon_vars[key] = sv
            box = ctk.CTkFrame(sr, corner_radius=10)
            box.grid(row=0, column=i, padx=5, sticky="ew")
            box.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(box, textvariable=sv,
                font=ctk.CTkFont(size=30, weight="bold"), text_color=color
            ).grid(row=0, column=0, pady=(12, 2))
            ctk.CTkLabel(box, text=label,
                font=ctk.CTkFont(size=11), text_color="gray"
            ).grid(row=1, column=0, pady=(0, 12))

        # ── Progress bar card ──────────────────────────────────────────────
        pgc = ctk.CTkFrame(mf, corner_radius=12)
        pgc.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        pgc.grid_columnconfigure(0, weight=1)

        pg_hdr = ctk.CTkFrame(pgc, fg_color="transparent")
        pg_hdr.grid(row=0, column=0, padx=20, pady=(14, 4), sticky="ew")
        pg_hdr.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(pg_hdr, text="Campaign Progress",
            font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=0, sticky="w")
        self._pct_var = ctk.StringVar(value="0 %")
        ctk.CTkLabel(pg_hdr, textvariable=self._pct_var,
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.WA_GREEN).grid(row=0, column=1, sticky="e")

        self._prog_bar = ctk.CTkProgressBar(pgc, height=18, corner_radius=9,
            progress_color=self.WA_GREEN)
        self._prog_bar.grid(row=1, column=0, padx=20, pady=(2, 6), sticky="ew")
        self._prog_bar.set(0)

        self._detail_var = ctk.StringVar(value="Campaign not started yet.")
        ctk.CTkLabel(pgc, textvariable=self._detail_var,
            font=ctk.CTkFont(size=11), text_color="gray").grid(
            row=2, column=0, padx=20, pady=(0, 14), sticky="w")

        # ── Log console card ───────────────────────────────────────────────
        lc = ctk.CTkFrame(mf, corner_radius=12)
        lc.grid(row=3, column=0, sticky="nsew")
        lc.grid_columnconfigure(0, weight=1)
        lc.grid_rowconfigure(1, weight=1)

        lh = ctk.CTkFrame(lc, fg_color="transparent")
        lh.grid(row=0, column=0, padx=20, pady=(12, 4), sticky="ew")
        lh.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(lh, text="📜  Activity Log",
            font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=0, sticky="w")

        btn_row = ctk.CTkFrame(lh, fg_color="transparent")
        btn_row.grid(row=0, column=1)
        ctk.CTkButton(btn_row, text="Clear", width=80, height=28,
            command=self._clear_log).grid(row=0, column=0, padx=(0, 6))
        ctk.CTkButton(btn_row, text="💾 Export", width=90, height=28,
            command=self._export_log).grid(row=0, column=1)

        self._log_box = ctk.CTkTextbox(
            lc, font=ctk.CTkFont(family="Courier New", size=11))
        self._log_box.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="nsew")
        self._log_box.configure(state="disabled")

        return mf

    # ══════════════════════════════════════════════════════════════════════════
    # EVENT HANDLERS — IMPORT
    # ══════════════════════════════════════════════════════════════════════════

    def _browse_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Data File",
            filetypes=[
                ("Supported Files", "*.xlsx *.xls *.csv"),
                ("Excel Files",     "*.xlsx *.xls"),
                ("CSV Files",       "*.csv"),
                ("All Files",       "*.*"),
            ],
        )
        if path:
            self._file_var.set(path)
            self._log(f"File selected: {os.path.basename(path)}")

    def _load_data(self) -> None:
        path = self._file_var.get()
        if path in ("No file selected.", "") or not os.path.exists(path):
            messagebox.showwarning("No File",
                "Please browse and select a valid .xlsx, .xls, or .csv file first.")
            return
        self._log(f"Loading file: {os.path.basename(path)} — please wait…")
        threading.Thread(target=self._load_data_thread,
                         args=(path,), daemon=True).start()

    def _load_data_thread(self, path: str) -> None:
        """Background thread — pushes result onto queue."""
        try:
            df, stats = self._data_handler.load_file(path)
            self._log_queue.put(("data_loaded", df, stats))
        except Exception as exc:
            self._log_queue.put(("log", "ERROR", f"Failed to load file: {exc}"))

    def _clear_data(self) -> None:
        self._df = None
        self._file_var.set("No file selected.")
        for sv in self._stat_vars.values():
            sv.set("0")
        self._col_menu.configure(values=["— load a file first —"])
        self._col_var.set("— load a file first —")
        self._preview_box.configure(state="normal")
        self._preview_box.delete("1.0", "end")
        self._preview_box.insert("end", "No data loaded yet.")
        self._preview_box.configure(state="disabled")
        self._log("Data cleared.")

    # ══════════════════════════════════════════════════════════════════════════
    # EVENT HANDLERS — COMPOSE
    # ══════════════════════════════════════════════════════════════════════════

    def _browse_attachment(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Media File",
            filetypes=[
                ("All Supported",
                 "*.jpg *.jpeg *.png *.gif *.webp *.mp4 *.avi *.mov *.pdf *.docx *.xlsx"),
                ("Images",    "*.jpg *.jpeg *.png *.gif *.bmp *.webp"),
                ("Videos",    "*.mp4 *.avi *.mov *.mkv *.3gp"),
                ("Documents", "*.pdf *.docx *.xlsx *.txt"),
                ("All Files", "*.*"),
            ],
        )
        if path:
            self._attachment = path
            size_mb = os.path.getsize(path) / (1024 * 1024)
            self._attach_lbl.configure(
                text=f"📎  {os.path.basename(path)}  ({size_mb:.2f} MB)",
                text_color=self.WA_GREEN,
            )
            self._log(f"Attachment selected: {os.path.basename(path)}")

    def _clear_attachment(self) -> None:
        self._attachment = None
        self._attach_lbl.configure(text="No attachment selected.", text_color="gray")
        self._log("Attachment cleared.")

    def _on_msg_key(self, _event=None) -> None:
        """Update the character-count label on every key press."""
        count = len(self._msg_box.get("1.0", "end-1c"))
        self._char_var.set(f"{count:,} characters")

    def _refresh_preview(self) -> None:
        """Re-render the message preview box."""
        msg = self._msg_box.get("1.0", "end-1c").strip()
        self._preview_msg.configure(state="normal")
        self._preview_msg.delete("1.0", "end")
        if self._attachment:
            self._preview_msg.insert("end",
                f"[Attachment: {os.path.basename(self._attachment)}]\n\n")
        self._preview_msg.insert("end", msg or "(empty message)")
        self._preview_msg.configure(state="disabled")

    # ══════════════════════════════════════════════════════════════════════════
    # EVENT HANDLERS — SETTINGS / CAMPAIGN
    # ══════════════════════════════════════════════════════════════════════════

    def _browse_profile(self) -> None:
        d = filedialog.askdirectory(title="Select Chrome Profile Directory")
        if d:
            self._profile_var.set(d)

    def _launch_browser(self) -> None:
        self._log("Launching Chrome — WhatsApp Web will open shortly…")
        threading.Thread(target=self._launch_browser_thread, daemon=True).start()

    def _launch_browser_thread(self) -> None:
        try:
            self._campaign_mgr.init_driver(
                self._profile_var.get(), self._headless_var.get()
            )
            self._log_queue.put(("log", "SUCCESS",
                "✅ Chrome launched! Please scan the QR code in the browser window."))
            self._log_queue.put(("log", "INFO",
                "⏳ Waiting for WhatsApp Web login (up to 3 minutes)…"))
            ok = self._campaign_mgr.wait_for_login(timeout=180)
            if ok:
                self._log_queue.put(("log", "SUCCESS",
                    "🔐 Login confirmed! WhatsApp Web is ready. You can start the campaign."))
            else:
                self._log_queue.put(("log", "ERROR",
                    "⏰ Login timed out. Close the browser and try again."))
        except Exception as exc:
            self._log_queue.put(("log", "ERROR", f"Browser launch failed: {exc}"))

    def _start_campaign(self) -> None:
        """Validate all inputs, extract phone list, fire campaign."""

        # ── Guard: data loaded? ───────────────────────────────────────────
        if self._df is None:
            messagebox.showwarning("No Data",
                "Please import and load a data file first (Import Data tab).")
            return

        # ── Guard: column selected? ───────────────────────────────────────
        col = self._col_var.get()
        if "load" in col.lower() or not col:
            messagebox.showwarning("No Column",
                "Please select the phone number column in the Import Data tab.")
            return

        # ── Guard: message or attachment? ─────────────────────────────────
        msg = self._msg_box.get("1.0", "end-1c").strip()
        if not msg and not self._attachment:
            messagebox.showwarning("No Content",
                "Please write a message or select an attachment before starting.")
            return

        # ── Guard: browser ready? ─────────────────────────────────────────
        if not self._campaign_mgr.is_driver_ready():
            messagebox.showwarning("Browser Not Ready",
                "Please click 'Launch Browser & Login' and scan the QR code first.")
            return

        # ── Parse numeric settings ────────────────────────────────────────
        try:
            base_delay  = float(self._delay_var.get())
            variance    = float(self._variance_var.get())
            batch_size  = int(self._batch_var.get())
            batch_pause = float(self._batch_pause_var.get())
            start_idx   = int(self._start_idx_var.get())
            end_idx     = int(self._end_idx_var.get())
            country_code = self._cc_var.get().strip()
        except ValueError:
            messagebox.showerror("Invalid Settings",
                "All delay / range fields must be numeric. Please check your settings.")
            return

        # ── Extract & validate phone numbers ──────────────────────────────
        try:
            entries, invalid = self._data_handler.extract_phone_list(
                self._df, col, country_code, start_idx, end_idx
            )
        except Exception as exc:
            messagebox.showerror("Data Error", str(exc))
            return

        if not entries:
            messagebox.showwarning("No Valid Numbers",
                "No valid phone numbers found in the selected column and range.\n"
                "Check the column name and country code setting.")
            return

        if invalid:
            self._log(f"⚠  {len(invalid)} rows skipped (invalid / unclean numbers).",
                      "WARNING")

        total = len(entries)
        self._log(f"✅  {total} valid numbers ready. Starting campaign…", "SUCCESS")

        # ── Reset monitor display ─────────────────────────────────────────
        for sv in self._mon_vars.values():
            sv.set("0")
        self._mon_vars["remain"].set(str(total))
        self._prog_bar.set(0)
        self._pct_var.set("0 %")
        self._detail_var.set(f"Starting — {total} numbers queued…")

        # ── Update control buttons ────────────────────────────────────────
        self._start_btn.configure(state="disabled")
        self._pause_btn.configure(state="normal", text="⏸  Pause")
        self._stop_btn.configure(state="normal")
        self._set_status("● Running", self.WA_GREEN)

        # ── Jump to monitor tab ───────────────────────────────────────────
        self._show_frame("monitor")

        # ── Fire! ─────────────────────────────────────────────────────────
        config = {
            "base_delay":  base_delay,
            "variance":    variance,
            "batch_size":  batch_size,
            "batch_pause": batch_pause,
            "message":     msg,
            "attachment":  self._attachment,
        }
        self._campaign_mgr.start_campaign(entries, config, self._log_queue)

    def _pause_campaign(self) -> None:
        if self._campaign_mgr.is_paused():
            self._campaign_mgr.resume()
            self._pause_btn.configure(text="⏸  Pause")
            self._set_status("● Running", self.WA_GREEN)
            self._log("▶  Campaign RESUMED.", "SUCCESS")
        else:
            self._campaign_mgr.pause()
            self._pause_btn.configure(text="▶  Resume")
            self._set_status("● Paused", self.ORANGE)
            self._log("⏸  Campaign PAUSED.", "WARNING")

    def _stop_campaign(self) -> None:
        if messagebox.askyesno("Stop Campaign",
                "Stop the campaign?\n\n"
                "Progress will be lost — you will need to restart from scratch."):
            self._campaign_mgr.stop()
            self._start_btn.configure(state="normal")
            self._pause_btn.configure(state="disabled", text="⏸  Pause")
            self._stop_btn.configure(state="disabled")
            self._set_status("● Stopped", self.RED)
            self._log("⏹  Campaign STOPPED by user.", "WARNING")

    # ══════════════════════════════════════════════════════════════════════════
    # LOG CONSOLE UTILITIES
    # ══════════════════════════════════════════════════════════════════════════

    def _clear_log(self) -> None:
        self._log_box.configure(state="normal")
        self._log_box.delete("1.0", "end")
        self._log_box.configure(state="disabled")

    def _export_log(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text File", "*.txt"), ("All Files", "*.*")],
            title="Save Activity Log",
        )
        if path:
            content = self._log_box.get("1.0", "end")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(content)
            self._log(f"Log exported → {path}", "SUCCESS")

    # ── Thread-safe logging ────────────────────────────────────────────────

    def _log(self, message: str, level: str = "INFO") -> None:
        """Push a log message onto the queue (safe from any thread)."""
        self._log_queue.put(("log", level, message))

    def _write_log(self, message: str, level: str = "INFO") -> None:
        """Directly write a formatted log entry into the console widget.
        Must be called from the GUI thread only."""
        ts     = datetime.now().strftime("%H:%M:%S")
        prefix = {"INFO": "ℹ", "SUCCESS": "✅", "ERROR": "❌",
                  "WARNING": "⚠️"}.get(level, "•")
        self._log_box.configure(state="normal")
        self._log_box.insert("end", f"[{ts}]  {prefix}  {message}\n")
        self._log_box.see("end")
        self._log_box.configure(state="disabled")

    def _set_status(self, text: str, color: str = "gray") -> None:
        self._status_lbl.configure(text=text, text_color=color)

    # ══════════════════════════════════════════════════════════════════════════
    # QUEUE POLLING  — runs every 100 ms in the GUI thread
    # ══════════════════════════════════════════════════════════════════════════

    def _poll_queue(self) -> None:
        """
        Drain the inter-thread queue and dispatch each message to the
        appropriate GUI update method.  Rescheduled via self.after().
        """
        try:
            while True:
                item = self._log_queue.get_nowait()
                kind = item[0]

                if kind == "log":
                    _, level, msg = item
                    self._write_log(msg, level)

                elif kind == "data_loaded":
                    _, df, stats = item
                    self._on_data_loaded(df, stats)

                elif kind == "progress":
                    _, data = item
                    self._on_progress(data)

                elif kind == "campaign_done":
                    _, stats = item
                    self._on_campaign_done(stats)

        except Exception:
            pass   # queue.Empty or any unexpected error — silently continue
        finally:
            self.after(100, self._poll_queue)   # reschedule every 100 ms

    # ── Queue callbacks ────────────────────────────────────────────────────

    def _on_data_loaded(self, df, stats: dict) -> None:
        """Called after the background file-loader thread finishes."""
        self._df = df
        cols     = list(df.columns)
        self._col_menu.configure(values=cols)
        self._col_var.set(cols[0] if cols else "—")

        self._stat_vars["total"].set(f"{stats['total']:,}")
        self._stat_vars["valid"].set(f"{stats['valid']:,}")
        self._stat_vars["dupes"].set(f"{stats['duplicates']:,}")
        self._stat_vars["invalid"].set(f"{stats['invalid']:,}")

        preview = df.head(50).to_string(index=True, max_cols=8)
        self._preview_box.configure(state="normal")
        self._preview_box.delete("1.0", "end")
        self._preview_box.insert("end", preview)
        self._preview_box.configure(state="disabled")

        self._write_log(
            f"Loaded {stats['total']:,} rows · {stats['valid']:,} valid · "
            f"{stats['duplicates']:,} duplicates removed",
            "SUCCESS",
        )

    def _on_progress(self, data: dict) -> None:
        """Update all monitor widgets with the latest campaign snapshot."""
        total   = max(data.get("total", 1), 1)
        sent    = data.get("sent",    0)
        failed  = data.get("failed",  0)
        skipped = data.get("skipped", 0)
        current = data.get("current", "")

        done      = sent + failed + skipped
        remaining = max(0, total - done)
        pct       = done / total

        self._mon_vars["sent"].set(str(sent))
        self._mon_vars["failed"].set(str(failed))
        self._mon_vars["skipped"].set(str(skipped))
        self._mon_vars["remain"].set(str(remaining))
        self._prog_bar.set(pct)
        self._pct_var.set(f"{pct * 100:.1f} %")
        if current:
            self._detail_var.set(
                f"Processing: +{current}   |   {done:,} / {total:,} done")

    def _on_campaign_done(self, stats: dict) -> None:
        """Final cleanup when the campaign worker thread exits."""
        self._start_btn.configure(state="normal")
        self._pause_btn.configure(state="disabled", text="⏸  Pause")
        self._stop_btn.configure(state="disabled")
        self._prog_bar.set(1.0)
        self._pct_var.set("100 %")
        self._set_status("● Completed", self.WA_GREEN)
        self._detail_var.set(
            f"Done!  ✅ Sent: {stats['sent']}   "
            f"❌ Failed: {stats['failed']}   "
            f"⏭ Skipped: {stats['skipped']}"
        )
        self._write_log(
            f"🎉 Campaign complete!  "
            f"Sent: {stats['sent']}  ·  "
            f"Failed: {stats['failed']}  ·  "
            f"Skipped: {stats['skipped']}",
            "SUCCESS",
        )
        messagebox.showinfo(
            "Campaign Complete",
            f"✅  Sent:    {stats['sent']}\n"
            f"❌  Failed:  {stats['failed']}\n"
            f"⏭  Skipped: {stats['skipped']}",
        )

    # ══════════════════════════════════════════════════════════════════════════
    # WINDOW CLOSE
    # ══════════════════════════════════════════════════════════════════════════

    def on_closing(self) -> None:
        """Prompt before quitting if a campaign is active."""
        if self._campaign_mgr.is_running():
            if messagebox.askyesno(
                "Exit", "A campaign is currently running.\nStop it and exit?"
            ):
                self._campaign_mgr.stop()
                self._campaign_mgr.quit_driver()
                self.destroy()
        else:
            self._campaign_mgr.quit_driver()
            self.destroy()
