import tkinter as tk
from tkinter import Toplevel, Label
from PIL import Image, ImageTk
import time
import threading

def add_hover_effect(widget, normal_bg, hover_bg):
    """Adds hover background change to any button or widget."""
    def on_enter(e):
        widget['bg'] = hover_bg
    def on_leave(e):
        widget['bg'] = normal_bg
    widget.bind("<Enter>", on_enter)
    widget.bind("<Leave>", on_leave)

class CreateToolTip(object):
    """Creates a tooltip for a given widget."""
    def __init__(self, widget, text='widget info'):
        self.waittime = 500  # in milliseconds
        self.wraplength = 180  # in pixels
        self.widget = widget
        self.text = text
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.leave)
        self.widget.bind("<ButtonPress>", self.leave)
        self.id = None
        self.tipwindow = None

    def enter(self, event=None):
        self.schedule()

    def leave(self, event=None):
        self.unschedule()
        self.hidetip()

    def schedule(self):
        self.unschedule()
        self.id = self.widget.after(self.waittime, self.showtip)

    def unschedule(self):
        id_ = self.id
        self.id = None
        if id_:
            self.widget.after_cancel(id_)

    def showtip(self, event=None):
        x = y = 0
        x, y, cx, cy = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 30
        y += self.widget.winfo_rooty() + 30
        self.tipwindow = tw = Toplevel(self.widget)
        tw.wm_overrideredirect(True)  # no border or titlebar
        tw.wm_geometry(f"+{x}+{y}")
        label = tk.Label(tw, text=self.text, justify='left',
                         background="#ffffe0", relief='solid', borderwidth=1,
                         wraplength=self.wraplength)
        label.pack(ipadx=1)

    def hidetip(self):
        tw = self.tipwindow
        self.tipwindow = None
        if tw:
            tw.destroy()

def show_splash(root, logo_path="TIRDSphereLogo.png", duration=2):
    splash = Toplevel(root)
    splash.overrideredirect(True)
    splash.configure(bg="white")

    width, height = 300, 300
    screen_width = splash.winfo_screenwidth()
    screen_height = splash.winfo_screenheight()
    x = (screen_width // 2) - (width // 2)
    y = (screen_height // 2) - (height // 2)
    splash.geometry(f"{width}x{height}+{x}+{y}")

    try:
        img = Image.open(logo_path).resize((200, 200), Image.LANCZOS)
        logo = ImageTk.PhotoImage(img)
        label = tk.Label(splash, image=logo, bg="white")
        label.image = logo
        label.pack(expand=True, fill="both")
    except Exception as e:
        tk.Label(splash, text="Loading...", font=("Arial", 16), bg="white").pack(expand=True)

    # Make root invisible until splash is done
    root.withdraw()

    def close_splash():
        time.sleep(duration)
        splash.destroy()
        root.deiconify()  # show main window

    threading.Thread(target=close_splash, daemon=True).start()
    splash.update()
