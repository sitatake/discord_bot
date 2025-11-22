import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
import sys
import os
import asyncio
from dotenv import load_dotenv
from main import create_bot


def get_base_path():
    """Get the base path for resources, works for both development and PyInstaller bundle."""
    if getattr(sys, "frozen", False):
        # Running in a PyInstaller bundle
        return sys._MEIPASS
    else:
        # Running in normal Python environment
        return os.path.dirname(os.path.abspath(__file__))


class TextRedirector(object):
    def __init__(self, widget, tag="stdout", root=None):
        self.widget = widget
        self.tag = tag
        self.root = root  # Tkinter root for thread-safe UI updates
        self.buffer = []
        self.scheduled = False

    def write(self, str):
        if self.root:
            # Schedule UI update on main thread
            self.buffer.append(str)
            if not self.scheduled:
                self.scheduled = True
                self.root.after(10, self._flush_buffer)
        else:
            # Fallback to direct update (not thread-safe)
            self._write_direct(str)

    def _flush_buffer(self):
        self.scheduled = False
        if self.buffer:
            text = "".join(self.buffer)
            self.buffer.clear()
            self._write_direct(text)

    def _write_direct(self, str):
        self.widget.configure(state="normal")
        self.widget.insert("end", str, (self.tag,))
        self.widget.see("end")
        self.widget.configure(state="disabled")

    def flush(self):
        pass


class BotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Discord Bot Controller")
        self.root.geometry("600x400")

        # Status Frame
        self.status_frame = ttk.Frame(root, padding="10")
        self.status_frame.pack(fill=tk.X)

        self.status_label = ttk.Label(
            self.status_frame,
            text="Status: Stopped",
            foreground="red",
            font=("Helvetica", 12, "bold"),
        )
        self.status_label.pack(side=tk.LEFT)

        # Control Frame
        self.control_frame = ttk.Frame(root, padding="10")
        self.control_frame.pack(fill=tk.X)

        self.start_button = ttk.Button(
            self.control_frame, text="Start Bot", command=self.start_bot
        )
        self.start_button.pack(side=tk.LEFT, padx=5)

        self.stop_button = ttk.Button(
            self.control_frame,
            text="Stop Bot",
            command=self.stop_bot,
            state=tk.DISABLED,
        )
        self.stop_button.pack(side=tk.LEFT, padx=5)

        # Log Area
        self.log_frame = ttk.LabelFrame(root, text="Logs", padding="5")
        self.log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.log_text = scrolledtext.ScrolledText(
            self.log_frame, state="disabled", height=15
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.tag_config("stderr", foreground="red")
        self.log_text.tag_config("stdout", foreground="white")

        # Redirect stdout and stderr
        sys.stdout = TextRedirector(self.log_text, "stdout", root=self.root)
        sys.stderr = TextRedirector(self.log_text, "stderr", root=self.root)

        self.bot_thread = None
        self.loop = None
        self.bot = None

    def start_bot(self):
        token = os.getenv("DISCORD_TOKEN")
        if not token:
            print("Error: DISCORD_TOKEN not found in environment or .env file.")
            return

        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.status_label.config(text="Status: Running", foreground="green")

        self.bot_thread = threading.Thread(
            target=self.run_bot, args=(token,), daemon=True
        )
        self.bot_thread.start()

    def run_bot(self, token):
        # Create a new event loop for the thread
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.bot = create_bot()
        try:
            self.loop.run_until_complete(self.bot.start(token))
        except Exception as e:
            print(f"Bot crashed: {e}")
        finally:
            self.loop.close()
            # Update GUI from main thread if needed (not doing here for simplicity, but ideally should)
            # Since we are in a thread, we should be careful updating GUI.
            # But for simple status updates, it might work or we might need root.after
            self.root.after(0, self.on_bot_stop)

    def stop_bot(self):
        if self.loop and self.loop.is_running() and self.bot:
            print("Stopping bot...")
            # Schedule the close coroutine in the bot's loop
            asyncio.run_coroutine_threadsafe(self.bot.close(), self.loop)
            self.stop_button.config(state=tk.DISABLED)
        else:
            print("Bot loop is not running.")

    def on_bot_stop(self):
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.status_label.config(text="Status: Stopped", foreground="red")
        print("Bot stopped.")


if __name__ == "__main__":
    # Load .env from the correct path (works for both dev and PyInstaller bundle)
    base_path = get_base_path()
    env_path = os.path.join(base_path, ".env")

    if os.path.exists(env_path):
        load_dotenv(env_path)
        print(f"Loaded .env from: {env_path}")
    else:
        print(f"Warning: .env file not found at {env_path}")
        print("Please set DISCORD_TOKEN environment variable manually.")

    root = tk.Tk()
    app = BotGUI(root)
    root.mainloop()
