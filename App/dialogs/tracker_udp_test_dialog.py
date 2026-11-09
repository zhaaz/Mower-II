"""Passive Anzeige der vom Hauptempfänger gelesenen UDP-Rohdatagramme."""

from __future__ import annotations

import queue
from datetime import datetime
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

from App.dialogs.dialog_keyboard import set_enter_default


ReceiverGetter = Callable[[], Any | None]
MAX_QUEUED_DATAGRAMS = 1000
MAX_TEXT_LINES = 3000
TRIM_TEXT_LINES = 1000


class TrackerUdpTestDialog:
    def __init__(
            self,
            *,
            parent: tk.Misc,
            receiver_getter: ReceiverGetter,
            configured_port: int,
    ) -> None:
        self.parent = parent
        self.receiver_getter = receiver_getter
        self.configured_port = int(configured_port)
        self.receiver: Any | None = None
        self.closed = False
        self.paused = False
        self.datagram_count = 0
        self.dropped_count = 0
        self.queue: queue.Queue[tuple[datetime, bytes, tuple[str, int]]] = queue.Queue(
            maxsize=MAX_QUEUED_DATAGRAMS
        )

        self.window = tk.Toplevel(parent)
        self.window.title("Tracker UDP-Rohdatentest")
        self.window.minsize(720, 420)
        self.window.geometry("900x600")
        self.window.transient(parent)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.bind("<Escape>", lambda _event: self.close())

        self.status_var = tk.StringVar()
        self.counter_var = tk.StringVar(value="Empfangen: 0 | Verworfen: 0")
        self.pause_text = tk.StringVar(value="Pause")
        self._build_ui()

    def _build_ui(self) -> None:
        root = ttk.Frame(self.window, padding=12)
        root.pack(fill=tk.BOTH, expand=True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)

        ttk.Label(
            root,
            text=(
                "Anzeige der unveränderten UDP-Nutzdaten vor der Auswertung. "
                "Der normale Tracker-Empfang bleibt dabei aktiv."
            ),
            wraplength=850,
        ).grid(row=0, column=0, sticky="ew", pady=(0, 8))

        info = ttk.Frame(root)
        info.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        info.columnconfigure(0, weight=1)
        ttk.Label(info, textvariable=self.status_var).grid(row=0, column=0, sticky="w")
        ttk.Label(info, textvariable=self.counter_var).grid(row=0, column=1, sticky="e")

        text_frame = ttk.Frame(root)
        text_frame.grid(row=2, column=0, sticky="nsew")
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)
        self.text = tk.Text(
            text_frame,
            wrap=tk.NONE,
            font=("Consolas", 10),
            state=tk.DISABLED,
        )
        y_scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.text.yview)
        x_scroll = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL, command=self.text.xview)
        self.text.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        buttons = ttk.Frame(root)
        buttons.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(buttons, textvariable=self.pause_text, command=self.toggle_pause).pack(
            side=tk.LEFT
        )
        ttk.Button(buttons, text="Leeren", command=self.clear).pack(side=tk.LEFT, padx=(8, 0))
        self.btn_close = ttk.Button(buttons, text="Schließen", command=self.close)
        self.btn_close.pack(side=tk.RIGHT)
        set_enter_default(self.window, self.btn_close)

    def show(self) -> None:
        self._update_loop()
        self.window.wait_window()

    def _update_loop(self) -> None:
        if self.closed:
            return

        self._attach_to_current_receiver()
        self._drain_queue()
        self.window.after(100, self._update_loop)

    def _attach_to_current_receiver(self) -> None:
        current = self.receiver_getter()
        if current is not self.receiver:
            self._detach_receiver()
            if current is not None and hasattr(current, "add_raw_datagram_listener"):
                current.add_raw_datagram_listener(self._on_raw_datagram)
                self.receiver = current

        running = bool(self.receiver is not None and getattr(self.receiver, "running", False))
        if running:
            port = getattr(self.receiver, "port", self.configured_port)
            pause_suffix = " | Anzeige pausiert" if self.paused else ""
            self.status_var.set(f"Empfang aktiv auf UDP-Port {port}{pause_suffix}")
        else:
            self.status_var.set(
                f"Kein Tracker-Empfang aktiv. Unter Tracker starten (Port {self.configured_port})."
            )

    def _detach_receiver(self) -> None:
        if self.receiver is not None and hasattr(self.receiver, "remove_raw_datagram_listener"):
            self.receiver.remove_raw_datagram_listener(self._on_raw_datagram)
        self.receiver = None

    def _on_raw_datagram(self, data: bytes, addr: tuple[str, int]) -> None:
        if self.closed or self.paused:
            return
        try:
            self.queue.put_nowait((datetime.now(), bytes(data), addr))
        except queue.Full:
            self.dropped_count += 1

    def _drain_queue(self) -> None:
        blocks: list[str] = []
        while True:
            try:
                received_at, data, addr = self.queue.get_nowait()
            except queue.Empty:
                break
            self.datagram_count += 1
            blocks.append(format_datagram(received_at, data, addr))

        if blocks:
            self.text.configure(state=tk.NORMAL)
            self.text.insert(tk.END, "".join(blocks))
            line_count = int(self.text.index("end-1c").split(".")[0])
            if line_count > MAX_TEXT_LINES:
                self.text.delete("1.0", f"{TRIM_TEXT_LINES}.0")
            self.text.see(tk.END)
            self.text.configure(state=tk.DISABLED)

        self.counter_var.set(
            f"Empfangen: {self.datagram_count} | Verworfen: {self.dropped_count}"
        )

    def toggle_pause(self) -> None:
        self.paused = not self.paused
        self.pause_text.set("Fortsetzen" if self.paused else "Pause")

    def clear(self) -> None:
        self.text.configure(state=tk.NORMAL)
        self.text.delete("1.0", tk.END)
        self.text.configure(state=tk.DISABLED)
        self.datagram_count = 0
        self.dropped_count = 0
        self.counter_var.set("Empfangen: 0 | Verworfen: 0")

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        self._detach_receiver()
        self.window.destroy()


def decode_raw_payload(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def format_datagram(received_at: datetime, data: bytes, addr: tuple[str, int]) -> str:
    timestamp = received_at.strftime("%H:%M:%S.%f")[:-3]
    payload = decode_raw_payload(data)
    if not payload:
        payload = "<leer>"
    if not payload.endswith("\n"):
        payload += "\n"
    return f"[{timestamp}] {addr[0]}:{addr[1]} | {len(data)} Bytes\n{payload}\n"


def show_tracker_udp_test_dialog(
        *,
        parent: tk.Misc,
        receiver_getter: ReceiverGetter,
        configured_port: int,
) -> None:
    TrackerUdpTestDialog(
        parent=parent,
        receiver_getter=receiver_getter,
        configured_port=configured_port,
    ).show()
