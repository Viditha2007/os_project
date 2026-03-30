import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import time
import random
from buffer import BoundedBuffer
from threads import Producer, Consumer

# ── Theme constants ────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG      = "#0d1117"
PANEL   = "#161b22"
BORDER  = "#30363d"
CYAN    = "#58d6f5"
GREEN   = "#3fb950"
RED     = "#f85149"
YELLOW  = "#d29922"
WHITE   = "#e6edf3"
SUBTEXT = "#8b949e"

FONT_TITLE = ("Courier New", 22, "bold")
FONT_MONO  = ("Courier New", 13)
FONT_SMALL = ("Courier New", 11)


class ProfessionalVisualizer(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("OS Lab  ·  Thread Synchronization Visualizer")
        self.geometry("1160x780")
        self.resizable(True, True)
        self.configure(fg_color=BG)

        self.buffer     = BoundedBuffer(size=10)
        self.producers  = []
        self.consumers  = []
        self.method     = "condition"
        self.start_time = time.time()
        self.running    = False
        self.history    = {"time": [], "queue": [], "throughput": []}

        self._build_ui()
        self._update_loop()

    # ── UI Construction ────────────────────────────────────────────────────────

    def _build_ui(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=0)
        hdr.pack(fill="x")

        ctk.CTkLabel(
            hdr,
            text="⚙  PRODUCER–CONSUMER  SYNCHRONIZATION  LAB",
            font=FONT_TITLE,
            text_color=CYAN,
        ).pack(side="left", padx=24, pady=14)

        self.status_dot = ctk.CTkLabel(hdr, text="● IDLE",
                                       font=FONT_SMALL, text_color=YELLOW)
        self.status_dot.pack(side="right", padx=24)

        # Method selector
        mf = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=8)
        mf.pack(fill="x", padx=16, pady=(10, 0))

        ctk.CTkLabel(mf, text="SYNC METHOD:", font=FONT_MONO,
                     text_color=SUBTEXT).pack(side="left", padx=14, pady=10)

        self.method_var = ctk.StringVar(value="condition")
        for label, val, colour in [
            ("Condition Variables  (Recommended)", "condition", CYAN),
            ("Semaphores",                         "semaphore", GREEN),
            ("Mutex Only  →  Race Condition Demo", "mutex",     RED),
        ]:
            ctk.CTkRadioButton(
                mf, text=label, variable=self.method_var, value=val,
                font=FONT_SMALL, text_color=colour,
                border_color=colour, fg_color=colour,
            ).pack(side="left", padx=14)

        # Control buttons
        bf = ctk.CTkFrame(self, fg_color="transparent")
        bf.pack(pady=10)

        for txt, cmd, fg, hover in [
            ("▶  Start Simulation", self.start,         CYAN,   "#0d2233"),
            ("■  Stop",             self.stop,          RED,    "#2d1010"),
            ("↺  Reset",            self.reset,         YELLOW, "#2a2100"),
            ("⬇  Export Report",   self.export_report, GREEN,  "#0d2218"),
        ]:
            ctk.CTkButton(
                bf, text=txt, command=cmd,
                font=FONT_MONO,
                fg_color=PANEL, text_color=fg,
                border_color=fg, border_width=1,
                hover_color=hover,
                corner_radius=6, width=170, height=36,
            ).pack(side="left", padx=6)

        # Stat cards
        sf = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=8)
        sf.pack(fill="x", padx=16, pady=(0, 6))

        self.prod_label       = self._stat_card(sf, "PRODUCED",   "0",       GREEN)
        self.cons_label       = self._stat_card(sf, "CONSUMED",   "0",       CYAN)
        self.buf_label        = self._stat_card(sf, "BUFFER",     "0 / 10",  YELLOW)
        self.throughput_label = self._stat_card(sf, "THROUGHPUT", "0.00/s",  WHITE)
        self.elapsed_label    = self._stat_card(sf, "ELAPSED",    "0.0 s",   SUBTEXT)

        # Matplotlib graphs
        plt.style.use("dark_background")
        self.fig, (self.ax1, self.ax2) = plt.subplots(
            2, 1, figsize=(11, 4.4), facecolor=PANEL, tight_layout=True
        )
        self.fig.patch.set_facecolor(PANEL)
        for ax in (self.ax1, self.ax2):
            ax.set_facecolor(BG)
            ax.tick_params(colors=SUBTEXT, labelsize=8)
            for spine in ax.spines.values():
                spine.set_edgecolor(BORDER)

        self.canvas = FigureCanvasTkAgg(self.fig, self)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=16, pady=(0, 8))

        # Footer
        ctk.CTkLabel(
            self,
            text="OS Lab Project  ·  Producer–Consumer with Bounded Buffer  ·  Python Threading",
            font=FONT_SMALL, text_color=BORDER,
        ).pack(pady=(0, 6))

    def _stat_card(self, parent, title, value, colour):
        card = ctk.CTkFrame(parent, fg_color=BG, corner_radius=6)
        card.pack(side="left", expand=True, fill="x", padx=8, pady=8)
        ctk.CTkLabel(card, text=title, font=FONT_SMALL,
                     text_color=SUBTEXT).pack(pady=(6, 0))
        val_lbl = ctk.CTkLabel(card, text=value,
                               font=("Courier New", 20, "bold"),
                               text_color=colour)
        val_lbl.pack(pady=(0, 6))
        return val_lbl

    # ── Simulation Control ─────────────────────────────────────────────────────

    def start(self):
        self._stop_threads()
        self.buffer     = BoundedBuffer(size=10)
        self.history    = {"time": [], "queue": [], "throughput": []}
        self.start_time = time.time()
        self.running    = True
        self.method     = self.method_var.get()

        for _ in range(3):
            p = Producer(self.buffer, self.method,
                         delay=random.uniform(0.3, 0.7))
            p.start()
            self.producers.append(p)

        for _ in range(2):
            c = Consumer(self.buffer, self.method,
                         delay=random.uniform(0.5, 1.0))
            c.start()
            self.consumers.append(c)

        self.status_dot.configure(text="● RUNNING", text_color=GREEN)

    def stop(self):
        self._stop_threads()
        self.running = False
        self.status_dot.configure(text="● STOPPED", text_color=RED)

    def reset(self):
        self._stop_threads()
        self.running    = False
        self.buffer     = BoundedBuffer(size=10)
        self.history    = {"time": [], "queue": [], "throughput": []}
        self.start_time = time.time()
        self.status_dot.configure(text="● IDLE", text_color=YELLOW)

        for lbl, val in [
            (self.prod_label,       "0"),
            (self.cons_label,       "0"),
            (self.buf_label,        "0 / 10"),
            (self.throughput_label, "0.00/s"),
            (self.elapsed_label,    "0.0 s"),
        ]:
            lbl.configure(text=val)

        for ax in (self.ax1, self.ax2):
            ax.clear()
        self.canvas.draw()

    def _stop_threads(self):
        for t in self.producers + self.consumers:
            t.running = False
        self.producers.clear()
        self.consumers.clear()

    # ── Live Update Loop ───────────────────────────────────────────────────────

    def _update_loop(self):
        if self.running:
            elapsed    = max(time.time() - self.start_time, 0.001)
            qsize      = self.buffer.buffer.qsize()
            total_prod = sum(p.produced for p in self.producers)
            throughput = total_prod / elapsed

            self.history["time"].append(round(elapsed, 1))
            self.history["queue"].append(qsize)
            self.history["throughput"].append(round(throughput, 2))

            for key in self.history:
                if len(self.history[key]) > 120:
                    self.history[key] = self.history[key][-120:]

            total_cons = sum(c.consumed for c in self.consumers)
            self.prod_label.configure(text=str(total_prod))
            self.cons_label.configure(text=str(total_cons))
            self.buf_label.configure(text=f"{qsize} / 10")
            self.throughput_label.configure(text=f"{throughput:.2f}/s")
            self.elapsed_label.configure(text=f"{elapsed:.1f} s")

            self.ax1.clear()
            self.ax2.clear()
            t_data = self.history["time"]

            self.ax1.plot(t_data, self.history["queue"],
                          color=CYAN, linewidth=1.8, alpha=0.9)
            self.ax1.fill_between(t_data, self.history["queue"],
                                  color=CYAN, alpha=0.08)
            self.ax2.plot(t_data, self.history["throughput"],
                          color=GREEN, linewidth=1.8, alpha=0.9)
            self.ax2.fill_between(t_data, self.history["throughput"],
                                  color=GREEN, alpha=0.08)

            for ax, title, ylabel in [
                (self.ax1, "Buffer Queue Size Over Time", "Items"),
                (self.ax2, "Throughput  (items / sec)",  "Rate"),
            ]:
                ax.set_facecolor(BG)
                ax.set_title(title, color=SUBTEXT, fontsize=9, loc="left", pad=4)
                ax.set_ylabel(ylabel, color=SUBTEXT, fontsize=8)
                ax.tick_params(colors=SUBTEXT, labelsize=8)
                ax.grid(True, color=BORDER, linewidth=0.5, linestyle="--")
                for spine in ax.spines.values():
                    spine.set_edgecolor(BORDER)

            self.canvas.draw_idle()

        self.after(400, self._update_loop)

    # ── Export ─────────────────────────────────────────────────────────────────

    def export_report(self):
        print("📤 Export button clicked!")   # debug

        elapsed    = max(time.time() - self.start_time, 0.001)
        total_prod = sum(p.produced for p in self.producers)
        total_cons = sum(c.consumed for c in self.consumers)

        # ── Determine save directory (same folder as this script) ──
        import os
        save_dir   = os.path.dirname(os.path.abspath(__file__))
        csv_path   = os.path.join(save_dir, "synchronization_report.csv")
        log_path   = os.path.join(save_dir, "sync_log.txt")

        csv_saved  = False
        log_saved  = False
        errors     = []

        # ── CSV via pandas (optional) ──
        try:
            import pandas as pd
            data = {
                "Method":               [self.method],
                "Total Produced":       [total_prod],
                "Total Consumed":       [total_cons],
                "Throughput (items/s)": [round(total_prod / elapsed, 2)],
                "Final Queue Size":     [self.buffer.buffer.qsize()],
                "Elapsed (s)":          [round(elapsed, 2)],
            }
            pd.DataFrame(data).to_csv(csv_path, index=False)
            csv_saved = True
            print(f"✅ CSV saved → {csv_path}")
        except ImportError:
            errors.append("pandas not installed — CSV skipped")
        except Exception as e:
            errors.append(f"CSV error: {e}")

        # ── Log file ──
        try:
            log_lines = self.buffer.log if hasattr(self.buffer, "log") else []
            with open(log_path, "w", encoding="utf-8") as f:
                f.write("\n".join(log_lines) if log_lines else "No log entries yet.")
            log_saved = True
            print(f"✅ Log saved → {log_path}")
        except Exception as e:
            errors.append(f"Log error: {e}")

        # ── Status bar update ──
        self.status_dot.configure(text="✔ EXPORTED", text_color=GREEN)
        self.title("✔ Exported  ·  synchronization_report.csv  &  sync_log.txt")

        # ── CTkToplevel popup (safe with customtkinter, no freeze) ──
        popup = ctk.CTkToplevel(self)
        popup.title("Export Result")
        popup.geometry("420x240")
        popup.configure(fg_color=PANEL)
        popup.grab_set()           # modal — blocks interaction with main window
        popup.focus_force()

        if errors:
            icon, colour, heading = "⚠", YELLOW, "Exported with warnings"
        else:
            icon, colour, heading = "✔", GREEN,  "Export successful!"

        ctk.CTkLabel(popup, text=f"{icon}  {heading}",
                     font=("Courier New", 16, "bold"),
                     text_color=colour).pack(pady=(20, 8))

        body = ""
        if csv_saved:
            body += f"• synchronization_report.csv\n"
        if log_saved:
            body += f"• sync_log.txt\n"
        body += f"\nSaved to:\n{save_dir}"
        if errors:
            body += "\n\nWarnings:\n" + "\n".join(errors)

        ctk.CTkLabel(popup, text=body,
                     font=("Courier New", 11),
                     text_color=WHITE,
                     justify="left").pack(padx=20, pady=4)

        ctk.CTkButton(popup, text="OK", width=100,
                      fg_color=colour, text_color=BG,
                      font=("Courier New", 12, "bold"),
                      command=popup.destroy).pack(pady=16)


if __name__ == "__main__":
    app = ProfessionalVisualizer()
    app.mainloop()