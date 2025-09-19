import tkinter as tk
from tkinter import ttk, messagebox
import time
import threading
import pyperclip
from ttkthemes import ThemedTk
from typing import Optional
from .config import CONFIG, ICONS
from .vault import VaultLogic
from .exceptions import VaultError, HIBPError
from .ui_components import EntryDialog, DetailsPane, ToolTip, center_window

class PasswordVaultApp:
    def __init__(self, root: ThemedTk):
        self.root = root
        self.vault_logic = VaultLogic()
        self.last_activity_time = time.time()
        self.auto_lock_job: Optional[str] = None
        self.clipboard_clear_job: Optional[str] = None 

        self._configure_root_window()
        self._setup_styles()
        
        self.main_frame = ttk.Frame(root)
        self.status_bar_var = tk.StringVar()
        self._setup_status_bar()
        
        self.setup_login_screen()

    def _configure_root_window(self):
        self.root.title(CONFIG["APP_NAME"])
        self.root.geometry("1400x800")
        center_window(self.root)

    def _setup_styles(self):
        style = ttk.Style()
        style.configure("Header.TLabel", font=('Helvetica', 16, 'bold'))
        style.configure("Accent.TButton", font=('Helvetica', 12, 'bold'), padding=10)

    def _setup_status_bar(self):
        status_bar = ttk.Label(
            self.root, textvariable=self.status_bar_var, relief=tk.SUNKEN, anchor=tk.W, padding=5
        )
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def update_status(self, message: str, duration_ms: Optional[int] = None):
        self.status_bar_var.set(message)
        if duration_ms:
            self.root.after(duration_ms, lambda: self.status_bar_var.set(""))

    def setup_login_screen(self):
        self.stop_auto_lock_timer()
        self.main_frame.destroy()
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(expand=True, fill=tk.BOTH)
        self.root.config(menu=tk.Menu(self.root))  

        login_frame = ttk.Frame(self.main_frame, padding="30")
        login_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        ttk.Label(login_frame, text=CONFIG['APP_NAME'], style="Header.TLabel").pack(pady=(0, 20))
        ttk.Label(login_frame, text="Master Password:").pack(pady=5)
        self.pass_entry = ttk.Entry(login_frame, show="*", width=35, font=("Arial", 12))
        self.pass_entry.pack(pady=5, ipady=3)
        self.pass_entry.focus_set()
        
        btn = ttk.Button(login_frame, text=f"{ICONS['unlock']} Unlock / Create", command=self.attempt_unlock, style="Accent.TButton")
        btn.pack(pady=20)
        
        self.root.bind('<Return>', lambda e: self.attempt_unlock())
        self.update_status("Vault Locked. Enter password to unlock or create a new vault.")
    
    def setup_main_interface(self):
        self.main_frame.destroy()
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)
        
        self._create_menu()
        self._bind_activity_listeners()

        pane = ttk.PanedWindow(self.main_frame, orient=tk.HORIZONTAL)
        pane.pack(fill=tk.BOTH, expand=True)
        
        left_pane = ttk.Frame(pane)
        self.details_pane = DetailsPane(pane, copy_callback=self.copy_to_clipboard)
        pane.add(left_pane, weight=2)
        pane.add(self.details_pane, weight=1)

        self._create_toolbar(left_pane).pack(fill=tk.X, side=tk.TOP, pady=(0, 5))
        self._create_treeview(left_pane).pack(fill=tk.BOTH, expand=True, side=tk.TOP)
        self._create_search_bar(left_pane).pack(fill=tk.X, side=tk.BOTTOM, pady=(5, 0))
        
        self.populate_treeview()
        self.start_auto_lock_timer()
        self.update_status("Vault unlocked successfully.", 5000)
        self.run_security_audit(show_report=False)

    def _create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label=f"{ICONS['lock']} Lock Vault", command=self.lock_vault)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label=f"{ICONS['audit']} Security Audit", command=self.run_security_audit)
        
    def _create_toolbar(self, parent) -> ttk.Frame:
        toolbar = ttk.Frame(parent)
        buttons = [
            ("Add", ICONS['add'], self.add_entry),
            ("Edit", ICONS['edit'], self.edit_entry),
            ("Delete", ICONS['delete'], self.delete_entry),
        ]
        for text, icon, cmd in buttons:
            btn = ttk.Button(toolbar, text=f"{icon} {text}", command=cmd)
            btn.pack(side=tk.LEFT, padx=3)
        return toolbar
        
    def _create_treeview(self, parent) -> ttk.Frame:
        tree_frame = ttk.Frame(parent)
        cols = ("name", "username", "status")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings")
        self.tree.heading("name", text="Name")
        self.tree.heading("username", text="Username")
        self.tree.heading("status", text="Status")
        self.tree.column("name", width=250)
        self.tree.column("username", width=200)
        self.tree.column("status", width=100, anchor=tk.CENTER)

        self.tree.tag_configure("red", background="#ffcdd2")
        self.tree.tag_configure("yellow", background="#fff9c4")
        self.tree.tag_configure("green", background="#c8e6c9")
        
        yscroll = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=yscroll.set)
        yscroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
        self.tree.bind("<Double-1>", lambda e: self.edit_entry())
        return tree_frame

    def _create_search_bar(self, parent) -> ttk.Frame:
        search_frame = ttk.Frame(parent)
        ttk.Label(search_frame, text="Search:").pack(side=tk.LEFT, padx=(0, 5))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self.filter_entries())
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        return search_frame

    def attempt_unlock(self):
        password = self.pass_entry.get()
        if not password: return
        self.update_status("Unlocking...")
        self.root.update_idletasks()
        try:
            status = self.vault_logic.unlock_vault(password)
            if status == "new_vault_created":
                messagebox.showinfo("Vault Created", "New vault created successfully. Welcome to ByteVault!", parent=self.root)
            self.setup_main_interface()
        except VaultError as e:
            messagebox.showerror("Error", str(e), parent=self.root)
            self.update_status(f"Error: {e}", 5000)

    def populate_treeview(self, entries=None):
        self.tree.selection_set([]) 
        self.tree.delete(*self.tree.get_children())
        if entries is None:
            entries = self.vault_logic.get_all_entries()
        original_indices = {id(entry): i for i, entry in enumerate(self.vault_logic.get_all_entries())}
        for entry in entries:
            original_index = original_indices.get(id(entry))
            if original_index is not None:
                status = entry.get("security_status", "green")
                self.tree.insert(
                     "", tk.END, iid=str(original_index),
                     tags=(status,),  
                     values=(entry.get("name"), entry.get("username"), status.capitalize())
                )
        self.on_tree_select()

    def filter_entries(self):
        filtered_entries = self.vault_logic.get_filtered_entries(self.search_var.get())
        self.populate_treeview(entries=filtered_entries)
    
    def on_tree_select(self, event=None):
        self._reset_activity_timer()
        idx = self._get_selected_entry_index()
        entry_data = self.vault_logic.get_entry(idx) if idx is not None else None
        self.details_pane.update_details(entry_data)

    def _get_selected_entry_index(self) -> Optional[int]:
        selection = self.tree.focus()
        return int(selection) if selection.isdigit() else None

    def add_entry(self):
        self._reset_activity_timer()
        dialog = EntryDialog(self.root, f"Add New Entry - {CONFIG['APP_NAME']}")
        if dialog.result:
            self.vault_logic.add_entry(dialog.result)
            self.filter_entries()
             
            self.run_security_audit(show_report=False)

    def edit_entry(self):
        self._reset_activity_timer()
        idx = self._get_selected_entry_index()
        if idx is None:
            messagebox.showinfo("Information", "Please select an entry to edit.", parent=self.root)
            return
            
        entry_data = self.vault_logic.get_entry(idx)
        dialog = EntryDialog(self.root, f"Edit Entry - {CONFIG['APP_NAME']}", entry_data=entry_data)
        if dialog.result:
            self.vault_logic.update_entry(idx, dialog.result)
            self.filter_entries()
            self.on_tree_select()
             
            self.run_security_audit(show_report=False)

    def delete_entry(self):
        self._reset_activity_timer()
        idx = self._get_selected_entry_index()
        if idx is None:
            messagebox.showinfo("Information", "Please select an entry to delete.", parent=self.root)
            return

        entry_name = self.vault_logic.get_entry(idx).get("name", "this entry")
        if messagebox.askyesno("Confirm Deletion", f"Are you sure you want to delete '{entry_name}'?", parent=self.root):
            self.vault_logic.delete_entry(idx)
            self.filter_entries()
             
            self.run_security_audit(show_report=False)
    
    def run_security_audit(self, show_report=True):  
        if self.vault_logic.is_locked(): return
        if show_report:
            self.update_status("Running security audit... this may take a moment.")
            self.root.config(cursor="watch")
            self.root.update()
         
        threading.Thread(
            target=self._run_audit_in_background, args=(show_report,), daemon=True
        ).start()
        
    def _run_audit_in_background(self, show_report: bool):
        entries = self.vault_logic.get_all_entries()
        passwords_map = {}
        hibp_cache = {}
        status_updates = []
         
        for i, entry in enumerate(entries):
            password = entry.get('password')
            if not password:
                status_updates.append((i, 'green'))
                continue
            
            passwords_map.setdefault(password, []).append(i)
            
            if password not in hibp_cache:
                try:
                    hibp_cache[password] = VaultLogic.check_password_hibp(password)
                except HIBPError:
                    hibp_cache[password] = -1  
         
        pwned_report, reused_report, weak_report = [], {}, []
        for i, entry in enumerate(entries):
            password = entry.get('password')
            name = entry.get("name", "Untitled")
            status = 'green'

            if not password:
                status = 'green'
            else:
                pwned_count = hibp_cache.get(password, 0)
                is_reused = len(passwords_map.get(password, [])) > 1
                is_weak = VaultLogic.calculate_password_strength(password)[0] <= 3
                
                if pwned_count > 0:
                    status = 'red'
                    pwned_report.append(f"{name} ({pwned_count:,} breaches)")
                elif is_reused:
                    status = 'yellow'
                     
                    if password not in reused_report:
                        reused_report[password] = [e.get('name', 'Untitled') for e in entries if e.get('password') == password]
                
                if is_weak:
                    weak_report.append(name)
            
            if entry.get('security_status') != status:
                status_updates.append((i, status))
        
        self.root.after(0, self._apply_audit_updates, status_updates, pwned_report, reused_report, weak_report, show_report)

    def _apply_audit_updates(self, status_updates, pwned, reused, weak, show_report):
        if status_updates:
            for index, new_status in status_updates:
                self.vault_logic.vault_entries[index]['security_status'] = new_status
            self.vault_logic.save_vault_data()
            self.populate_treeview()  
        
        if show_report:
            self.root.config(cursor="")
            self.update_status("Audit complete.", 5000)
            self._show_audit_results(pwned, list(reused.values()), weak)  

    def _show_audit_results(self, pwned, reused, weak):
        report_win = tk.Toplevel(self.root)
        report_win.title("Security Audit Results")
        report_win.geometry("700x500")
        center_window(report_win)

        notebook = ttk.Notebook(report_win)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        tabs = [
            (f"{ICONS['critical']} Pwned Passwords", pwned, False),
            (f"{ICONS['warning']} Reused Passwords", reused, True),
            (f"{ICONS['warning']} Weak Passwords", weak, False)
        ]
        for title, data, is_reused_list in tabs:
            frame = ttk.Frame(notebook)
            notebook.add(frame, text=f" {title} ({len(data)}) ")
            listbox = tk.Listbox(frame, height=10)
            listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            if not data:
                listbox.insert(tk.END, "  No issues found in this category. Great job!")
                listbox.itemconfig(0, {'fg': 'green'})
            elif is_reused_list:
                for names in data:
                    listbox.insert(tk.END, f"  Used for: {', '.join(names)}")
            else:
                for item in data:
                    listbox.insert(tk.END, f"  {item}")

    def lock_vault(self):
        self._clear_clipboard()  
        self.vault_logic.lock()
        self.setup_login_screen()

    def copy_to_clipboard(self, field_name: str, value: str):
        if not value: return
        try:
            pyperclip.copy(value)
            delay_sec = CONFIG['CLIPBOARD_CLEAR_DELAY_MS'] // 1000
            self.update_status(f"{field_name.capitalize()} copied. Clipboard will clear in {delay_sec}s.")
             
            if self.clipboard_clear_job:
                self.root.after_cancel(self.clipboard_clear_job)
            
            self.clipboard_clear_job = self.root.after(
                CONFIG['CLIPBOARD_CLEAR_DELAY_MS'], self._clear_clipboard
            )
        except pyperclip.PyperclipException:
            self.update_status("Error: Could not access the clipboard.", 5000)

    def _clear_clipboard(self):
        try:
            pyperclip.copy("")
            self.update_status("Clipboard cleared.", 3000)
        except pyperclip.PyperclipException:
            pass  
        finally:
            self.clipboard_clear_job = None

    def _bind_activity_listeners(self):
        for event in ["<KeyPress>", "<Button-1>", "<Motion>"]:
            self.root.bind_all(event, self._reset_activity_timer)

    def _reset_activity_timer(self, event=None):
        self.last_activity_time = time.time()
    
    def start_auto_lock_timer(self):
        self._reset_activity_timer()
        if self.auto_lock_job:
            self.root.after_cancel(self.auto_lock_job)
        self.auto_lock_job = self.root.after(15000, self._check_inactivity)  
        
    def stop_auto_lock_timer(self):
        if self.auto_lock_job:
            self.root.after_cancel(self.auto_lock_job)
        self.auto_lock_job = None

    def _check_inactivity(self):
        if not self.vault_logic.is_locked():
            idle_time_ms = (time.time() - self.last_activity_time) * 1000
            if idle_time_ms > CONFIG['AUTO_LOCK_DELAY_MS']:
                messagebox.showwarning("Auto-Lock", "Vault has been locked due to inactivity.", parent=self.root)
                self.lock_vault()
                return
            self.auto_lock_job = self.root.after(15000, self._check_inactivity)