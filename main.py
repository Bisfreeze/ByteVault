import tkinter as tk
from tkinter import messagebox

try:
    from ttkthemes import ThemedTk
    from src import PasswordVaultApp, CONFIG 
except ImportError as e:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        f"Missing Dependency - {CONFIG.get('APP_NAME', 'ByteVault')}",
        f"A required library is missing: '{e.name}'.\n\n"
        "Please install all dependencies from requirements.txt by running:\n"
        "pip install -r requirements.txt"
    )
    root.destroy()
    exit(1)

def main():
    root = ThemedTk(theme="adapta")
    app = PasswordVaultApp(root)

    def on_closing():
        if not app.vault_logic.is_locked():
            app.lock_vault()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()