import os
import sys
import threading
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

from db import init_db
from auth import ensure_default_admin, get_user, check_password, create_user, delete_user, get_all_users, update_password
from attendance import log_attendance, get_attendance_records, delete_attendance_by_filter, delete_all_attendance, get_filtered_records
from animation import CreateToolTip, add_hover_effect
from report import generate_pdf_report, generate_csv_report


# === Utilities ===
def resource_path(relative_path):
    if getattr(sys, 'frozen', False):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


# === Custom Popup Class ===
class CustomPopup(tk.Toplevel):
    def __init__(self, parent, title, message, emoji="ℹ️", bg="#041b60", fg="white"):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=bg)
        self.resizable(False, False)

        tk.Label(self, text=f"{emoji} {message}", bg=bg, fg=fg, font=("Arial", 11), wraplength=300, padx=20, pady=20).pack()
        tk.Button(self, text="OK", command=self.destroy, bg="#28a745", fg="white", padx=10, pady=5).pack(pady=(0, 10))

        self.update_idletasks()
        parent_x = parent.winfo_rootx()
        parent_y = parent.winfo_rooty()
        parent_width = parent.winfo_width()
        parent_height = parent.winfo_height()
        popup_width = self.winfo_width()
        popup_height = self.winfo_height()
        pos_x = parent_x + (parent_width // 2) - (popup_width // 2)
        pos_y = parent_y + (parent_height // 2) - (popup_height // 2)
        self.geometry(f"{popup_width}x{popup_height}+{pos_x}+{pos_y}")
        self.transient(parent)
        self.grab_set()


# === Main App ===
class AttendanceApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Attendance System")
        self.root.geometry("700x500")
        self.root.configure(bg="#041b60")
        self.root.iconbitmap(resource_path("logo.ico"))
        self.inactivity_timer = None

        init_db()
        ensure_default_admin()
        self.build_login_ui()

    def build_login_ui(self):
        frame = tk.Frame(self.root, bg="#042f66", padx=140, pady=40)
        frame.pack(expand=True)

        logo_img = Image.open(resource_path("TIRDSphereLogo.png")).resize((80, 60), Image.LANCZOS)
        self.logo = ImageTk.PhotoImage(logo_img)
        tk.Label(frame, image=self.logo, bg="#042f66").pack(pady=(0, 15))

        tk.Label(frame, text="TIRD's Attendance System", font=("Arial", 14, "bold"), fg="white", bg="#042f66").pack(pady=(0, 25))
        tk.Label(frame, text="Initials:", bg="#042f66", fg="white").pack(anchor="w")
        self.initials_entry = tk.Entry(frame, width=30)
        self.initials_entry.pack(pady=5)
        tk.Label(frame, text="Password:", bg="#042f66", fg="white").pack(anchor="w")
        self.password_entry = tk.Entry(frame, show="*", width=30)
        self.password_entry.pack(pady=5)

        buttons = [
            ("Login", "#007bff", "#0056b3", lambda: self.handle_attendance("login"), "Log your attendance"),
            ("Logout", "#dc3545", "#a52a2a", lambda: self.handle_attendance("logout"), "Log out for the day"),
            ("Admin Panel", "#343a40", "#1d1d1d", self.admin_panel, "Access Admin Panel"),
        ]

        for text, bg, hover, cmd, tip in buttons:
            btn = tk.Button(frame, text=text, bg=bg, fg="white", width=20, command=cmd)
            btn.pack(pady=5)
            CreateToolTip(btn, tip)
            add_hover_effect(btn, bg, hover)

    def handle_attendance(self, action):
        initials = self.initials_entry.get().strip().lower()
        password = self.password_entry.get().strip()
        user = get_user(initials)

        if user and check_password(password, user[2]):
            success, msg = log_attendance(initials, action)
            self.initials_entry.delete(0, tk.END)
            self.password_entry.delete(0, tk.END)

            emoji = "✅" if success else "⚠️"
            if success:
                greeting = f"Welcome {initials.upper()} 👋" if action == "login" else f"Goodbye {initials.upper()} 👋"
                CustomPopup(self.root, "Attendance", f"{greeting}\n{msg}", emoji)
            else:
                CustomPopup(self.root, "Notice", msg, emoji="⚠️")
        else:
            CustomPopup(self.root, "Login Failed", "❌ Invalid credentials. Try again.", emoji="🚫")

    def admin_panel(self):
        initials = self.initials_entry.get().strip().lower()
        password = self.password_entry.get().strip()
        user = get_user(initials)

        if user and check_password(password, user[2]) and user[3] == 'admin':
            self.initials_entry.delete(0, tk.END)
            self.password_entry.delete(0, tk.END)
            self.open_admin_panel()
            if initials == "admin" and password == "admin123":
                CustomPopup(self.admin_win, "Security Alert", "⚠️ You're using default admin credentials. Please update.")
        else:
            CustomPopup(self.root, "Access Denied", "🚫 Admin access denied. Only admins are allowed.")

    def open_admin_panel(self):
        self.admin_win = tk.Toplevel(self.root)
        self.admin_win.title("Admin Panel")
        self.admin_win.geometry("1100x850")
        self.admin_win.configure(bg="#041b60")
        self.admin_win.iconbitmap(resource_path("logo.ico"))
        # self.admin_win.transient(self.root)
        # self.admin_win.grab_set()
        self.start_inactivity_timer()

        self.build_user_management()
        self.build_filter_section()
        self.build_attendance_table()
        self.build_admin_actions()

        self.admin_win.bind_all("<Any-KeyPress>", self.reset_timer)
        self.admin_win.bind_all("<Motion>", self.reset_timer)

    # === Admin Panel Building Blocks ===
    def build_user_management(self):
        container = tk.Frame(self.admin_win, bg="#041b60")
        container.pack(fill="x", padx=10, pady=10)

        user_frame = tk.LabelFrame(container, text="User Management", bg="#041b60", fg="white", padx=10, pady=10)
        user_frame.pack(side="left", fill="both", expand=True, padx=5)

        tk.Label(user_frame, text="Initials:", bg="#041b60", fg="white").grid(row=0, column=0, sticky="e")
        initials = tk.Entry(user_frame, width=25)
        initials.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(user_frame, text="Password:", bg="#041b60", fg="white").grid(row=1, column=0, sticky="e")
        password = tk.Entry(user_frame, show="*", width=25)
        password.grid(row=1, column=1, padx=5, pady=5)

        tk.Label(user_frame, text="Role:", bg="#041b60", fg="white").grid(row=2, column=0, sticky="e")
        role = ttk.Combobox(user_frame, values=["user", "admin"], state="readonly", width=23)
        role.set("user")
        role.grid(row=2, column=1, padx=5, pady=5)

        btn_frame = tk.Frame(user_frame, bg="#041b60")
        btn_frame.grid(row=3, column=0, columnspan=2, pady=10)
        tk.Button(btn_frame, text="Create User", bg="#28a745", fg="white", command=lambda: self.create_user(initials.get(), password.get(), role.get())).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Delete User", bg="#dc3545", fg="white", command=lambda: self.delete_user(initials.get())).pack(side="left", padx=5)

        list_frame = tk.LabelFrame(container, text="User List & Reset", bg="#041b60", fg="white", padx=10, pady=10)
        list_frame.pack(side="left", fill="both", expand=True, padx=5)

        self.user_tree = ttk.Treeview(list_frame, columns=("Initials", "Role"), show="headings")
        self.user_tree.heading("Initials", text="Initials")
        self.user_tree.heading("Role", text="Role")
        self.user_tree.pack(fill="both", expand=True)

        action_bar = tk.Frame(list_frame, bg="#041b60")
        action_bar.pack(pady=5)
        tk.Button(action_bar, text="Reset Password", bg="#17a2b8", fg="white", command=self.prompt_password_reset).pack(side="left", padx=5)
        tk.Button(action_bar, text="Refresh List", bg="#6c757d", fg="white", command=self.populate_user_list).pack(side="left", padx=5)

        self.populate_user_list()

        pass

    def build_filter_section(self):
        frame = tk.LabelFrame(self.admin_win, text="Filter & Report", bg="#041b60", fg="white", padx=10, pady=10)
        frame.pack(fill="x", padx=10)
        tk.Label(frame, text="Filter by Initials or Date:", bg="#041b60", fg="white").grid(row=0, column=0, sticky="w")
        self.filter_entry = tk.Entry(frame, width=30)
        self.filter_entry.grid(row=0, column=1, padx=5)

        self.export_option = ttk.Combobox(frame, values=["PDF", "CSV"], width=10)
        self.export_option.set("PDF")
        self.export_option.grid(row=0, column=2, padx=5)

        tk.Button(frame, text="Search", command=lambda: self.apply_filter(self.filter_entry.get(), self.tree), bg="#17a2b8", fg="white").grid(row=0, column=3, padx=5)
        tk.Button(frame, text="Delete Filtered", command=self.confirm_delete_filtered, bg="#dc3545", fg="white").grid(row=0, column=4, padx=5)

        pass

    def build_attendance_table(self):
        frame = tk.LabelFrame(self.admin_win, text="Attendance Records", bg="#041b60", fg="white", padx=10, pady=10)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("Initials", "Date", "Login Time", "Logout Time")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=200)
        self.tree.pack(fill="both", expand=True)
        self.populate_tree(self.tree, get_attendance_records())

        pass

    def build_admin_actions(self):
        row = tk.Frame(self.admin_win, bg="#041b60")
        row.pack(pady=10)

        actions = [
            ("Download Filtered Report", self.download_filtered_report, "#17a2b8"),
            ("Download Entire Report", lambda: self.export_report(get_attendance_records(), "All Records", self.export_option), "#007bff"),
            ("Delete Entire Report", self.confirm_delete_all, "#dc3545"),
            ("Refresh", lambda: self.refresh_tree(self.tree), "#6c757d")
        ]

        for text, cmd, color in actions:
            btn = tk.Button(row, text=text, bg=color, fg="white", command=cmd)
            btn.pack(side="left", padx=5)
            CreateToolTip(btn, text)
            add_hover_effect(btn, color, "#333333")
        pass

    # === Utility Methods (use CustomPopup instead of messagebox) ===
    def download_filtered_report(self):
        if hasattr(self, 'last_filtered'):
            filtered, query = self.last_filtered
            if not filtered:
                CustomPopup(self.admin_win, "No Records", f"😕 No records match '{query}'. Try again.")
                return

            format = self.export_option.get()
            if format == "CSV":
                generate_csv_report(filtered, title_suffix=query)
            else:
                generate_pdf_report(filtered, title_suffix=query)

            CustomPopup(self.admin_win, "Report Ready", f"📥 {format} report for '{query}' generated successfully.")
        else:
            CustomPopup(self.admin_win, "No Filter", "⚠️ Use the search filter before downloading a report.")

    def export_report(self, records, title, export_option):
        if not records:
            CustomPopup(self.admin_win, "Nothing to Export", "📂 No attendance records available.")
            return

        format = export_option.get()
        if format == "CSV":
            generate_csv_report(records, title_suffix=title)
        else:
            generate_pdf_report(records, title_suffix=title)

        CustomPopup(self.admin_win, "Export Successful", f"✅ All records exported as {format}.")

    def populate_tree(self, tree, records):
        tree.delete(*tree.get_children())
        for row in records:
            tree.insert("", "end", values=row)
          
    def refresh_tree(self, tree):
        self.populate_tree(tree, get_attendance_records())

    def apply_filter(self, query, tree):
        q = query.strip().lower()
        if not q:
            return CustomPopup(self.admin_win, "Filter Required", "🔎 Please enter a filter term to search.")
        filtered = get_filtered_records(q)
        if not filtered:
            return CustomPopup(self.admin_win, "No Match Found", f"📭 No records found matching '{q}'.")
        self.populate_tree(tree, filtered)
        self.last_filtered = (filtered, q)


    def create_user(self, initials, password, role):
        if not all([initials, password, role]):
            return CustomPopup(self.admin_win, "Missing Info", "❗ Please fill all user fields before proceeding.")
        if create_user(initials.strip().lower(), password, role):
            CustomPopup(self.admin_win, "User Created", f"✅ User '{initials}' has been successfully created.")
            self.populate_user_list()
        else:
            CustomPopup(self.admin_win, "Duplicate User", f"⚠️ User '{initials}' already exists. Try a different name.")

    def delete_user(self, initials):
        if not initials:
            CustomPopup(self.admin_win, "Missing Initials", "⚠️ Please enter initials to delete a user.")
            return

        def proceed_delete():
            self.request_admin_credentials(lambda: delete_user(initials.strip().lower()))
            self.populate_user_list()

        confirm = tk.Toplevel(self.admin_win)
        confirm.title("Confirm Delete")
        confirm.geometry("350x150")
        confirm.configure(bg="#041b60")
        confirm.iconbitmap(resource_path("logo.ico"))
        confirm.transient(self.admin_win)
        confirm.grab_set()

        tk.Label(confirm, text=f"⚠️ Are you sure you want to delete user '{initials}'?", bg="#041b60", fg="white", wraplength=320, pady=20).pack()
        btn_frame = tk.Frame(confirm, bg="#041b60")
        btn_frame.pack()

        tk.Button(btn_frame, text="Yes", bg="#dc3545", fg="white", command=lambda: [proceed_delete(), confirm.destroy()]).pack(side="left", padx=10)
        tk.Button(btn_frame, text="No", bg="#6c757d", fg="white", command=confirm.destroy).pack(side="left", padx=10)

  
    def confirm_delete_all(self):
        def confirm_action():
            self.request_admin_credentials(
                delete_all_attendance,
                "Delete All Records",
                "🗑️ This will permanently delete ALL attendance records.\nAre you sure?"
            )

        # Custom confirmation dialog
        confirm = tk.Toplevel(self.admin_win)
        confirm.title("Confirm Bulk Delete")
        confirm.geometry("360x160")
        confirm.configure(bg="#041b60")
        confirm.iconbitmap(resource_path("logo.ico"))
        confirm.transient(self.admin_win)
        confirm.grab_set()

        tk.Label(confirm, text="⚠️ Are you sure you want to delete ALL attendance records?", bg="#041b60", fg="white", wraplength=340, pady=20).pack()
        btns = tk.Frame(confirm, bg="#041b60")
        btns.pack()
        tk.Button(btns, text="Yes, Delete All", bg="#dc3545", fg="white", command=lambda: [confirm_action(), confirm.destroy()]).pack(side="left", padx=10)
        tk.Button(btns, text="Cancel", bg="#6c757d", fg="white", command=confirm.destroy).pack(side="left", padx=10)

    def confirm_delete_filtered(self):
        query = self.filter_entry.get().strip()
        if not query:
            return CustomPopup(self.admin_win, "Filter Required", "🧾 Please enter filter text to delete specific records.")

        def confirm_action():
            self.request_admin_credentials(
                lambda: delete_attendance_by_filter(query),
                "Delete Filtered Records",
                f"🗑️ This will delete all attendance entries matching '{query}'. Are you sure?"
            )

        # Custom confirmation dialog
        confirm = tk.Toplevel(self.admin_win)
        confirm.title("Confirm Delete")
        confirm.geometry("360x160")
        confirm.configure(bg="#041b60")
        confirm.iconbitmap(resource_path("logo.ico"))
        confirm.transient(self.admin_win)
        confirm.grab_set()

        tk.Label(confirm, text=f"⚠️ Delete all records matching '{query}'?", bg="#041b60", fg="white", wraplength=340, pady=20).pack()
        btns = tk.Frame(confirm, bg="#041b60")
        btns.pack()
        tk.Button(btns, text="Yes, Delete", bg="#dc3545", fg="white", command=lambda: [confirm_action(), confirm.destroy()]).pack(side="left", padx=10)
        tk.Button(btns, text="Cancel", bg="#6c757d", fg="white", command=confirm.destroy).pack(side="left", padx=10)

    def request_admin_credentials(self, action, title="Confirm", confirm_text="Are you sure?"):
        win = tk.Toplevel(self.admin_win)
        win.title(title)
        win.geometry("250x200")
        win.configure(bg="#041b60")
        win.iconbitmap(resource_path("logo.ico"))
        win.transient(self.admin_win)
        win.grab_set()

        tk.Label(win, text="Admin Initials:", bg="#041b60", fg="white").pack()
        initials = tk.Entry(win); initials.pack()
        tk.Label(win, text="Admin Password:", bg="#041b60", fg="white").pack()
        password = tk.Entry(win, show="*"); password.pack()

        def check():
            user = get_user(initials.get().strip().lower())
            if user and check_password(password.get(), user[2]) and user[3] == 'admin':
                action()
                self.refresh_tree(self.tree)
                win.destroy()
                CustomPopup(self.admin_win, "Done", "✅ Operation completed successfully.")
            else:
                CustomPopup(win, "Access Denied", "🚫 Invalid admin credentials.")

        tk.Button(win, text="Confirm", bg="#dc3545", fg="white", command=check).pack(pady=10)

    def prompt_password_reset(self):
        selected = self.user_tree.selection()
        if not selected:
            return CustomPopup(self.admin_win, "Selection Required", "⚠️ Please select a user first from the list.")

        user = self.user_tree.item(selected[0])['values'][0]

        win = tk.Toplevel(self.admin_win)
        win.title("Reset Password")
        win.geometry("300x250")
        win.configure(bg="#041b60")
        win.iconbitmap(resource_path("logo.ico"))
        win.transient(self.admin_win)
        win.grab_set()

        tk.Label(win, text="Admin Initials:", bg="#041b60", fg="white").pack()
        initials = tk.Entry(win); initials.pack()
        tk.Label(win, text="Admin Password:", bg="#041b60", fg="white").pack()
        password = tk.Entry(win, show="*"); password.pack()
        tk.Label(win, text="New Password:", bg="#041b60", fg="white").pack()
        new_pw = tk.Entry(win, show="*"); new_pw.pack()

        def reset():
            admin = get_user(initials.get().strip().lower())
            if admin and check_password(password.get(), admin[2]) and admin[3] == 'admin':
                update_password(user, new_pw.get())
                win.destroy()
                CustomPopup(self.admin_win, "Update Success", "Password updated👍.")
            else:
                CustomPopup(self.admin_win, "Authentication Failed", "🚫 Invalid admin credentials. Please try again.")

        tk.Button(win, text="Confirm", bg="#28a745", fg="white", command=reset).pack(pady=10)
  
    def populate_user_list(self):
        self.user_tree.delete(*self.user_tree.get_children())
        for user in get_all_users():
            self.user_tree.insert("", "end", values=(user[0], user[1]))


    # === Inactivity Auto-Close ===
    def start_inactivity_timer(self):
        if self.inactivity_timer:
            self.inactivity_timer.cancel()
        self.inactivity_timer = threading.Timer(300, self.auto_close_admin_panel)
        self.inactivity_timer.start()

    def reset_timer(self, _=None):
        self.start_inactivity_timer()

    def auto_close_admin_panel(self):
        if self.admin_win and self.admin_win.winfo_exists():
            self.admin_win.destroy()
            CustomPopup(self.root, "Session Ended", "🔒 Admin panel closed due to inactivity.")


# === Run App ===
if __name__ == "__main__":
    root = tk.Tk()
    app = AttendanceApp(root)
    root.mainloop()
