"""Keep one Tk plot responsive while the terminal waits for input."""

import multiprocessing as mp
import os
import signal


def _window(pipe, visible):
    # Tk needs its own process main thread. The console owns Ctrl+C.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        import tkinter as tk
    except ImportError:
        return
    try:
        root = tk.Tk()
    except tk.TclError:  # No graphical display.
        return
    root.withdraw()
    try:
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
        from matplotlib.figure import Figure
    except ImportError:
        root.destroy()
        return
    import plots

    figure = Figure(figsize=(9, 6.6), layout="constrained", facecolor="white")
    canvas = FigureCanvasTkAgg(figure, master=root)
    toolbar = NavigationToolbar2Tk(canvas, root)
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def hide():
        visible.clear()
        root.withdraw()

    def draw(axis, rows, point, seconds, refresh):
        if refresh and not visible.is_set():
            return
        if seconds is None:
            plots.sweep_figure(axis, rows, point, figure=figure)
            root.title(f"HyperShock | {axis} sweep")
        else:
            plots.replay_figure(seconds, figure=figure)
            root.title("HyperShock | Synthetic replay")
        toolbar.update()  # Discard navigation history for the previous axes.
        canvas.draw()
        if not refresh:
            root.deiconify()
            root.lift()
            visible.set()

    def receive():
        try:
            if pipe.poll():
                request = pipe.recv()
                try:
                    draw(*request)
                except Exception as exc:  # Report renderer errors back to the console.
                    pipe.send(str(exc))
                else:
                    pipe.send(True)
        except (EOFError, OSError):
            root.quit()
            return
        root.after(40, receive)

    root.protocol("WM_DELETE_WINDOW", hide)
    root.after(0, receive)
    root.mainloop()
    root.destroy()


class LivePlot:
    """One reusable, independently serviced window per interactive session."""

    def __init__(self):
        self._process = None

    @property
    def visible(self):
        return (self._process is not None and self._process.is_alive()
                and self._visible.is_set())

    def show(self, axis, rows, point, seconds, *, refresh=False):
        """Wait for the first draw, never for window dismissal. False requests fallback."""
        if refresh and not self.visible:
            return False
        if os.environ.get("MPLBACKEND", "").lower() == "agg":
            return False
        try:
            if self._process is None or not self._process.is_alive():
                self.close()
                ctx = mp.get_context("spawn")
                self._visible = ctx.Event()
                self._pipe, child = ctx.Pipe()
                self._process = ctx.Process(target=_window, args=(child, self._visible),
                                            daemon=True)
                try:
                    self._process.start()
                finally:
                    child.close()
            self._pipe.send((axis, rows, point, seconds, refresh))
            if self._pipe.poll(15):
                result = self._pipe.recv()
                if result is not True:
                    raise ValueError(result)
                return True
        except (EOFError, OSError):
            pass  # Missing Tk or an unavailable display closes the child pipe.
        except KeyboardInterrupt:
            self.close()
            raise
        self.close()
        return False

    def close(self):
        if self._process is None:
            return
        self._pipe.close()  # EOF stops the Tk event loop.
        if self._process.pid is not None:
            self._process.join(timeout=1)
            if self._process.is_alive():
                self._process.terminate()
                self._process.join(timeout=1)
        self._process.close()
        self._process = None
