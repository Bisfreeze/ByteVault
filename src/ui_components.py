import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import time
from typing import Dict, Optional, Any, Union
import pyperclip
import pyotp
from .config import ICONS
from .vault import VaultLogic

def center_window(win: Union[tk.Tk, tk.Toplevel]):
    win.update_idletasks()
    width = win.winfo_width()
    height = win.winfo_height()
    x = (win.winfo_screenwidth() // 2) - (width // 2)
    y = (win.winfo_screenheight() // 2) - (height // 2)
    win.geometry(f'{width}x{height}+{x}+{y}')

class ToolTip:
    def __init__(self, widget, text: str):
        self.widget, self.text = widget, text
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.leave)
        self.id, self.tw = None, None

    def enter(self, event=None): self.id = self.widget.after(500, self.show)
    def leave(self, event=None): self.hide()
    def show(self):
        self.hide()
        x, y, _, _ = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 20
        self.tw = tk.Toplevel(self.widget)
        self.tw.wm_overrideredirect(True)
        self.tw.wm_geometry(f"+{x}+{y}")
        tk.Label(self.tw, text=self.text, bg="#FFFFE0", relief='solid', borderwidth=1).pack(ipadx=1)
    def hide(self):
        if self.id: self.widget.after_cancel(self.id)
        if self.tw: self.tw.destroy()
        self.id, self.tw = None, None

class EntryDialog(simpledialog.Dialog):
    def __init__(self, parent, title, entry_data=None, entry_index=None):
        self.entry_data = entry_data if entry_data else {}
        self.entry_index = entry_index
        self.password_history = self.entry_data.get("history", [])
        super().__init__(parent, title)

    def body(self, master):
        self.geometry("800x500") 
        
        ttk.Label(master, text="Name:").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        self.name_entry = ttk.Entry(master, width=60)
        self.name_entry.grid(row=0, column=1, columnspan=3, sticky="ew", padx=10, pady=5)
        self.name_entry.insert(0, self.entry_data.get("name", ""))

        ttk.Label(master, text="Username:").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        self.username_entry = ttk.Entry(master, width=60)
        self.username_entry.grid(row=1, column=1, columnspan=3, sticky="ew", padx=10, pady=5)
        self.username_entry.insert(0, self.entry_data.get("username", ""))

        ttk.Label(master, text="Password:").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        self.pass_frame = ttk.Frame(master)
        self.pass_frame.grid(row=2, column=1, columnspan=3, sticky="ew")
        self.password_entry = ttk.Entry(self.pass_frame, width=40, show="*")
        self.password_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10,5), pady=5)
        self.password_entry.insert(0, self.entry_data.get("password", ""))
        self.password_entry.bind("<KeyRelease>", self.update_password_strength)

        self.show_btn = ttk.Button(self.pass_frame, text=ICONS['visible'], command=self.toggle_pass_visibility, width=3)
        self.show_btn.pack(side=tk.LEFT)
        gen_btn = ttk.Button(self.pass_frame, text=ICONS['generate'], command=self.generate_password, width=3)
        gen_btn.pack(side=tk.LEFT, padx=5)
        hist_btn = ttk.Button(self.pass_frame, text=ICONS['history'], command=self.show_history, width=3, state="disabled" if not self.password_history else "normal")
        hist_btn.pack(side=tk.LEFT)
        
        strength_frame = ttk.Frame(master)
        strength_frame.grid(row=3, column=1, columnspan=3, sticky="ew", padx=10, pady=2)
        self.strength_bar = ttk.Progressbar(strength_frame, maximum=7, length=200)
        self.strength_bar.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.strength_label = ttk.Label(strength_frame, text="Strength: N/A", width=15)
        self.strength_label.pack(side=tk.LEFT, padx=5)
        self.update_password_strength()

        ttk.Label(master, text="URL:").grid(row=4, column=0, sticky="w", padx=10, pady=5)
        self.url_entry = ttk.Entry(master, width=60)
        self.url_entry.grid(row=4, column=1, columnspan=3, sticky="ew", padx=10, pady=5)
        self.url_entry.insert(0, self.entry_data.get("url", ""))

        ttk.Label(master, text="Notes:").grid(row=5, column=0, sticky="nw", padx=10, pady=5)
        self.notes_text = tk.Text(master, height=5, wrap=tk.WORD, relief=tk.SOLID, borderwidth=1)
        self.notes_text.grid(row=5, column=1, columnspan=3, sticky="ew", padx=10, pady=5)
        self.notes_text.insert(tk.END, self.entry_data.get("notes", ""))
        
        ttk.Label(master, text="TOTP Secret:").grid(row=6, column=0, sticky="w", padx=10, pady=5)
        self.totp_entry = ttk.Entry(master, width=60)
        self.totp_entry.grid(row=6, column=1, columnspan=3, sticky="ew", padx=10, pady=5)
        self.totp_entry.insert(0, self.entry_data.get("totp_secret", ""))
        
        center_window(self) 
        return self.name_entry

    def toggle_pass_visibility(self):
        if self.password_entry.cget('show') == '*':
            self.password_entry.config(show="")
            self.show_btn.config(text=ICONS['hidden'])
        else:
            self.password_entry.config(show="*")
            self.show_btn.config(text=ICONS['visible'])

    def update_password_strength(self, event=None):
        score, text, color = VaultLogic.calculate_password_strength(self.password_entry.get())
        self.strength_bar['value'] = score
        self.strength_label.config(text=text, foreground=color)
    
    def generate_password(self):
        dialog = GeneratePasswordDialog(self)
        if dialog.result:
            self.password_entry.delete(0, tk.END)
            self.password_entry.insert(0, dialog.result)
            self.update_password_strength()

    def show_history(self):
        if not self.password_history:
            messagebox.showinfo("Password History", "No previous passwords found.", parent=self)
            return
        
        msg_lines = ["Password History (most recent first):\n"]
        for i, item in enumerate(self.password_history):
            pw = item.get('password', 'N/A')
            ts = time.strftime('%Y-%m-%d', time.localtime(item.get('timestamp', 0)))
            msg_lines.append(f"{i+1}. '{pw}' (saved {ts})")
        
        messagebox.showinfo("Password History", "\n".join(msg_lines), parent=self)
        
    def validate(self):
        if not self.name_entry.get().strip():
            messagebox.showerror("Error", "The 'Name' field is required.", parent=self)
            return False
        return True

    def apply(self):
        self.result = {
            "name": self.name_entry.get().strip(),
            "username": self.username_entry.get().strip(),
            "password": self.password_entry.get(),
            "url": self.url_entry.get().strip(),
            "notes": self.notes_text.get("1.0", tk.END).strip(),
            "totp_secret": self.totp_entry.get().strip().replace(" ", "")
        }

class GeneratePasswordDialog(simpledialog.Dialog):
    def __init__(self, parent):
        super().__init__(parent, "Generate Password")

    def body(self, master):
        self.geometry("400x350")
        master.pack_configure(fill="both", expand=True)

        options_frame = ttk.LabelFrame(master, text="Options", padding=10)
        options_frame.pack(padx=10, pady=10, fill="x")

        ttk.Label(options_frame, text="Password Length:").grid(row=0, column=0, sticky="w", pady=5)
        self.length_var = tk.IntVar(value=16)
        ttk.Spinbox(options_frame, from_=8, to=64, textvariable=self.length_var, width=5).grid(row=0, column=1, sticky="w")

        self.uppercase_var = tk.BooleanVar(value=True)
        self.lowercase_var = tk.BooleanVar(value=True)
        self.digits_var = tk.BooleanVar(value=True)
        self.symbols_var = tk.BooleanVar(value=True)

        ttk.Checkbutton(options_frame, text="Uppercase (A-Z)", variable=self.uppercase_var).grid(row=1, column=0, columnspan=2, sticky="w")
        ttk.Checkbutton(options_frame, text="Lowercase (a-z)", variable=self.lowercase_var).grid(row=2, column=0, columnspan=2, sticky="w")
        ttk.Checkbutton(options_frame, text="Digits (0-9)", variable=self.digits_var).grid(row=3, column=0, columnspan=2, sticky="w")
        ttk.Checkbutton(options_frame, text="Symbols (!@#$)", variable=self.symbols_var).grid(row=4, column=0, columnspan=2, sticky="w")

        result_frame = ttk.LabelFrame(master, text="Generated Password", padding=10)
        result_frame.pack(padx=10, pady=5, fill="x")

        self.generated_pass_entry = ttk.Entry(result_frame, font=("Courier", 12), state="readonly")
        self.generated_pass_entry.pack(side="left", fill="x", expand=True, ipady=3)
        
        copy_btn = ttk.Button(result_frame, text=ICONS['copy'], command=self.copy_to_clipboard, width=3)
        copy_btn.pack(side="left", padx=(5,0))
        ToolTip(copy_btn, "Copy to clipboard")

        generate_btn = ttk.Button(master, text=f"{ICONS['generate']} Generate New", command=self.generate_and_show_password)
        generate_btn.pack(pady=5)
        
        self.generate_and_show_password()
        center_window(self)
        return self.generated_pass_entry

    def generate_and_show_password(self):
        if not any([self.uppercase_var.get(), self.lowercase_var.get(), self.digits_var.get(), self.symbols_var.get()]):
            messagebox.showwarning("Warning", "Please select at least one character set.", parent=self)
            return

        new_password = VaultLogic.generate_password(
            length=self.length_var.get(),
            use_upper=self.uppercase_var.get(),
            use_lower=self.lowercase_var.get(),
            use_digits=self.digits_var.get(),
            use_symbols=self.symbols_var.get()
        )
        self.generated_pass_entry.config(state="normal")
        self.generated_pass_entry.delete(0, tk.END)
        self.generated_pass_entry.insert(0, new_password)
        self.generated_pass_entry.config(state="readonly")

    def copy_to_clipboard(self):
        if password := self.generated_pass_entry.get():
            pyperclip.copy(password)

    def buttonbox(self):
        box = ttk.Frame(self)
        ttk.Button(box, text="Use This Password", width=18, command=self.ok, default=tk.ACTIVE).pack(side=tk.LEFT, padx=5, pady=5)
        ttk.Button(box, text="Cancel", width=10, command=self.cancel).pack(side=tk.LEFT, padx=5, pady=5)
        self.bind("<Return>", self.ok)
        self.bind("<Escape>", self.cancel)
        box.pack()

    def validate(self):
        if not self.generated_pass_entry.get():
            messagebox.showwarning("Warning", "No password has been generated.", parent=self)
            return False
        return True

    def apply(self):
        self.result = self.generated_pass_entry.get()

class DetailsPane(ttk.Frame):
    def __init__(self, parent, copy_callback, *args, **kwargs): 
        super().__init__(parent, *args, **kwargs)
        self.copy_callback = copy_callback 
        self.totp_job: Optional[str] = None
        self.entry: Optional[Dict[str, Any]] = None
        self._create_widgets()

    def _create_widgets(self):
        self.config(padding=10, relief=tk.RIDGE, borderwidth=2)
        
        self.header = ttk.Label(self, text="Select an item to view details", font=("Helvetica", 14, "bold"), anchor="center")
        self.header.pack(pady=10, fill=tk.X)
        
        self.fields: Dict[str, Dict[str, Union[ttk.Entry, ttk.Button, tk.Text]]] = {}
        
        for name in ["Username", "Password"]:
            frame = ttk.Frame(self)
            frame.pack(fill=tk.X, padx=5, pady=(8, 0))
            ttk.Label(frame, text=f"{name}:").pack(side=tk.LEFT)

            entry_frame = ttk.Frame(self)
            entry_frame.pack(fill=tk.X, padx=5, pady=2)

            widget = ttk.Entry(entry_frame, state="readonly")
            if name == "Password":
                widget.config(show="*")
            widget.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=2)
            
            copy_btn = ttk.Button(
                entry_frame, text=ICONS['copy'], width=3, state="disabled",
                command=lambda n=name.lower(): self.copy_field(n)
            )
            copy_btn.pack(side=tk.LEFT, padx=(5, 0))
            ToolTip(copy_btn, f"Copy {name}")

            self.fields[name.lower()] = {"widget": widget, "copy_btn": copy_btn}

        for name in ["URL", "Notes"]:
            frame = ttk.Frame(self)
            frame.pack(fill=tk.X, padx=5, pady=(8, 0))
            ttk.Label(frame, text=f"{name}:").pack(side=tk.LEFT)

            if name == "Notes":
                widget = tk.Text(self, height=4, state="disabled", wrap=tk.WORD, relief=tk.SOLID, borderwidth=1)
                widget.pack(fill=tk.BOTH, padx=5, pady=2, ipady=2, expand=True)
            else:
                widget = ttk.Entry(self, state="readonly")
                widget.pack(fill=tk.X, padx=5, pady=2, ipady=2)
            self.fields[name.lower()] = {"widget": widget}

        self.totp_frame = ttk.Frame(self)
        self.totp_code_label = ttk.Label(self.totp_frame, text="N/A", font=("Courier", 20, "bold"), foreground="blue")
        self.totp_progress = ttk.Progressbar(self.totp_frame, maximum=30)
    
    def copy_field(self, field_name: str):
        """Uses the callback to copy the field's value."""
        if self.entry and (value := self.entry.get(field_name)):
            self.copy_callback(field_name, value)

    def update_details(self, entry: Optional[Dict[str, Any]]):
        self.entry = entry
        if self.totp_job: self.after_cancel(self.totp_job)

        is_entry_selected = entry is not None

        if not is_entry_selected:
            self.header.config(text="Select an item to view details")
        else:
            self.header.config(text=entry.get("name", "No Name"))

        for key, field_map in self.fields.items():
            widget = field_map["widget"]
            widget.config(state="normal")
            
            value = str(entry.get(key, "")) if is_entry_selected else ""
            
            if isinstance(widget, tk.Text):
                widget.delete("1.0", tk.END)
                widget.insert("1.0", value)
                widget.config(state="disabled")
            else: 
                widget.delete(0, tk.END)
                widget.insert(0, value)
                widget.config(state="readonly")
            
            if "copy_btn" in field_map:
                field_map["copy_btn"].config(state="normal" if is_entry_selected else "disabled")

        if is_entry_selected and entry.get("totp_secret"):
            self.totp_frame.pack(fill=tk.X, pady=15, padx=5)
            self.totp_code_label.pack()
            self.totp_progress.pack(fill=tk.X, padx=20, pady=5)
            self._update_totp()
        else:
            self.totp_frame.pack_forget()
    
    def _update_totp(self):
        if not self.entry or not (secret := self.entry.get("totp_secret")): return
        try:
            totp = pyotp.TOTP(secret)
            self.totp_code_label.config(text=f"{totp.now():>06s}")
            self.totp_progress['value'] = 30 - (int(time.time()) % 30)
            self.totp_job = self.after(1000, self._update_totp)
        except Exception:
            self.totp_code_label.config(text="Invalid Key")
            if self.totp_job: self.after_cancel(self.totp_job)