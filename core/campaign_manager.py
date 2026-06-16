"""
core/campaign_manager.py
────────────────────────
Orchestrates the bulk-messaging campaign in a background thread.

Design principles:
  • The GUI thread NEVER blocks — all heavy work runs in CampaignWorker.
  • Pause / resume / stop are handled via threading.Event objects so
    signals propagate within half a second regardless of what the worker
    is currently doing.
  • All status messages and progress updates are pushed onto a queue.Queue
    that the GUI polls every 100 ms (see MainWindow._poll_queue).
  • Delay between messages = base ± random(variance), floored at 3 s.
    This mimics human behaviour and reduces WhatsApp rate-limit risk.
"""

import queue
import random
import threading
import time

from core.whatsapp_sender import WhatsAppSender


class CampaignManager:
    """
    Owns one WhatsAppSender (Chrome session) and one worker thread.
    Public interface is fully thread-safe to call from the GUI thread.
    """

    def __init__(self) -> None:
        self.sender = WhatsAppSender()

        # ── Threading controls ──────────────────────────────────────────────
        self._thread:       threading.Thread | None = None
        self._stop_event  = threading.Event()   # set()   → stop immediately
        self._pause_event = threading.Event()   # clear() → pause; set() → run
        self._pause_event.set()                 # not paused at startup

        # ── State ───────────────────────────────────────────────────────────
        self._running      = False
        self._paused       = False
        self._driver_ready = False

    # ── Driver / WhatsApp login ────────────────────────────────────────────────

    def init_driver(self, profile_dir: str, headless: bool = False) -> None:
        """Launch Chrome and open WhatsApp Web."""
        self.sender.init_driver(profile_dir, headless)

    def wait_for_login(self, timeout: int = 180) -> bool:
        """Block until QR-code login succeeds or timeout elapses."""
        ok = self.sender.wait_for_login(timeout)
        self._driver_ready = ok
        return ok

    def is_driver_ready(self) -> bool:
        """True only when Chrome is open AND the user is logged in."""
        if not self._driver_ready:
            return False
        try:
            return self.sender.is_logged_in()
        except Exception:
            return False

    # ── Campaign lifecycle ─────────────────────────────────────────────────────

    def start_campaign(
        self,
        phone_entries: list[dict],
        config:        dict,
        log_queue:     queue.Queue,
    ) -> None:
        """
        Spin up the background worker thread.

        Args:
            phone_entries: Output of DataHandler.extract_phone_list —
                           a list of {"phone": "923…", "row": {col: val}}.
            config:        Dict with keys:
                             base_delay  (float) – seconds between messages
                             variance    (float) – ± random seconds added
                             batch_size  (int)   – messages before a long break
                             batch_pause (float) – seconds for the long break
                             message     (str)   – text/caption template
                             attachment  (str|None) – absolute file path
            log_queue:     Shared queue used to send updates to the GUI.
        """
        self._stop_event.clear()
        self._pause_event.set()
        self._running = True
        self._paused  = False

        self._thread = threading.Thread(
            target=self._worker,
            args=(phone_entries, config, log_queue),
            daemon=True,
            name="WA-CampaignWorker",
        )
        self._thread.start()

    def pause(self) -> None:
        """Pause after the current send completes."""
        self._pause_event.clear()
        self._paused = True

    def resume(self) -> None:
        """Resume a paused campaign."""
        self._pause_event.set()
        self._paused = False

    def stop(self) -> None:
        """Stop the campaign at the next check-point (≤ 0.5 s)."""
        self._stop_event.set()
        self._pause_event.set()   # unblock if currently waiting on pause
        self._running = False
        self._paused  = False

    def is_running(self) -> bool:
        return self._running

    def is_paused(self) -> bool:
        return self._paused

    def quit_driver(self) -> None:
        """Safely close the Chrome session."""
        try:
            self.sender.quit()
        except Exception:
            pass

    # ── Worker (background thread) ─────────────────────────────────────────────

    def _worker(
        self,
        phone_entries: list[dict],
        config:        dict,
        q:             queue.Queue,
    ) -> None:
        """
        Main loop — runs entirely in the worker thread.
        Pushes typed tuples to `q` for the GUI to consume.

        Queue message shapes:
          ("log",           level: str,  message: str)
          ("progress",      data:  dict)               – live stats snapshot
          ("campaign_done", stats: dict)               – final tally
        """
        # ── Unpack config ───────────────────────────────────────────────────
        base_delay  = float(config.get("base_delay",  15))
        variance    = float(config.get("variance",     5))
        batch_size  = int  (config.get("batch_size",  50))
        batch_pause = float(config.get("batch_pause", 60))
        message     = str  (config.get("message",    ""))
        attachment  = config.get("attachment")          # str path or None
        total       = len(phone_entries)

        stats         = {"sent": 0, "failed": 0, "skipped": 0}
        sent_in_batch = 0

        # ── Convenience closures ────────────────────────────────────────────
        def log(msg: str, level: str = "INFO") -> None:
            q.put(("log", level, msg))

        def push_progress(current: str = "") -> None:
            q.put(("progress", {**stats, "total": total, "current": current}))

        # ── Announce start ──────────────────────────────────────────────────
        log(f"🚀 Campaign started — {total} numbers queued.", "SUCCESS")
        log(
            f"⏱  Base delay: {base_delay}s ±{variance}s  |  "
            f"Batch: {batch_size} msgs → {batch_pause}s break"
        )

        # ── Main loop ───────────────────────────────────────────────────────
        for idx, entry in enumerate(phone_entries):
            phone    = entry["phone"]
            row_data = entry.get("row", {})

            # ── Stop check ───────────────────────────────────────────────
            if self._stop_event.is_set():
                log("⏹  Campaign stopped by user.", "WARNING")
                break

            # ── Pause wait (blocks here until resumed or stopped) ─────────
            if not self._pause_event.is_set():
                log("⏸  Paused — waiting for Resume…", "WARNING")
                self._pause_event.wait()
                if self._stop_event.is_set():
                    log("⏹  Stopped while paused.", "WARNING")
                    break
                log("▶  Resumed.", "SUCCESS")

            # ── Personalise message ───────────────────────────────────────
            text = self._personalise(message, row_data)

            push_progress(phone)
            log(f"📤  [{idx + 1}/{total}]  Sending → +{phone}")

            # ── Send ──────────────────────────────────────────────────────
            result = self.sender.send_message(phone, text, attachment)

            if result["success"]:
                stats["sent"] += 1
                sent_in_batch += 1
                log(f"✅  Sent to +{phone}", "SUCCESS")
            else:
                stats["failed"] += 1
                sent_in_batch += 1
                log(f"❌  Failed +{phone} — {result['error']}", "ERROR")

            push_progress(phone)

            # ── Batch break ───────────────────────────────────────────────
            if batch_size > 0 and sent_in_batch >= batch_size:
                sent_in_batch = 0
                if not self._stop_event.is_set():
                    log(
                        f"☕  Batch of {batch_size} done. "
                        f"Taking a {batch_pause}s break…",
                        "WARNING",
                    )
                    self._interruptible_sleep(batch_pause)

            # ── Per-message delay (skip after the very last message) ──────
            if not self._stop_event.is_set() and idx < total - 1:
                delay = self._rand_delay(base_delay, variance)
                log(f"⏳  Waiting {delay:.1f}s before next message…")
                self._interruptible_sleep(delay)

        # ── Teardown ────────────────────────────────────────────────────────
        self._running = False
        q.put(("campaign_done", dict(stats)))

    # ── Private helpers ────────────────────────────────────────────────────────

    @staticmethod
    def _personalise(template: str, row_data: dict) -> str:
        """
        Replace {column_name} placeholders with actual row values.

        Example:
            template  = "Hi {name}, your offer code is {code}."
            row_data  = {"name": "Ali", "code": "XYZ10"}
            → "Hi Ali, your offer code is XYZ10."

        Matching is case-insensitive; missing or NaN values become "".
        """
        msg = template
        for key, val in row_data.items():
            placeholder = "{" + str(key).strip().lower() + "}"
            safe = "" if (val is None or str(val).lower() in ("nan", "none", "")) else str(val)
            msg = msg.replace(placeholder, safe)
        return msg

    @staticmethod
    def _rand_delay(base: float, variance: float) -> float:
        """
        Compute a randomised delay: base ± uniform(0, variance).
        Always returns at least 3.0 seconds to avoid WhatsApp blocks.
        """
        return max(3.0, base + random.uniform(-variance, variance))

    def _interruptible_sleep(self, seconds: float) -> None:
        """
        Sleep in 0.5-second slices so stop/pause signals are
        detected quickly without busy-waiting.
        """
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if self._stop_event.is_set():
                return
            # Re-check pause inside the sleep (campaign may be paused mid-wait)
            if not self._pause_event.is_set():
                self._pause_event.wait()
                if self._stop_event.is_set():
                    return
            remaining = deadline - time.monotonic()
            time.sleep(min(0.5, max(0.0, remaining)))
