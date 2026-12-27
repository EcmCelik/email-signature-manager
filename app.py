"""Tkinter desktop interface for Email Signature Manager."""
from __future__ import annotations
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from signature_generator import SignatureData, create_preview, write_signature
from outlook_installer import install_signature, configure_outlook_picture_embedding

PROJECT_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))

class SignatureApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Email Signature Manager")
        self.geometry("780x690")
        self.minsize(690, 640)
        self.configure(bg="#f4f7fb")
        self.fields = {}
        self.logo = None
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TLabel", background="#ffffff", foreground="#334155", font=("Segoe UI", 10))
        style.configure("TEntry", padding=5)
        style.configure("TButton", padding=(12, 8), font=("Segoe UI", 10))
        style.configure("Primary.TButton", background="#087e8b", foreground="#ffffff", font=("Segoe UI", 10, "bold"))
        style.map("Primary.TButton", background=[("active", "#096775"), ("disabled", "#a1b3ba")])
        self.build_ui()

    def build_ui(self):
        header = tk.Frame(self, bg="#172b4d", padx=26, pady=17)
        header.pack(fill="x")
        tk.Label(header, text="Email Signature Manager", font=("Segoe UI", 21, "bold"), bg="#172b4d", fg="white").pack(anchor="w")
        tk.Label(header, text="Create, preview and export professional email signatures.", font=("Segoe UI", 10), bg="#172b4d", fg="#dce7f2").pack(anchor="w", pady=(4, 0))
        form = tk.Frame(self, bg="white", padx=24, pady=14, highlightbackground="#dce4ec", highlightthickness=1)
        form.pack(fill="both", expand=True, padx=22, pady=(16, 8))
        labels = [
            ("name", "Full name *"), ("title", "Job title *"), ("secondary_title", "Secondary title"),
            ("company", "Company"), ("phone", "Phone"), ("email", "Email"), ("website", "Website"),
            ("linkedin", "LinkedIn URL"), ("instagram", "Instagram URL"), ("tagline", "Tagline"),
        ]
        for i, (key, label) in enumerate(labels):
            ttk.Label(form, text=label).grid(row=i, column=0, sticky="w", pady=3, padx=(0, 18))
            entry = ttk.Entry(form)
            entry.grid(row=i, column=1, sticky="ew", pady=3)
            self.fields[key] = entry
        row = len(labels)
        ttk.Label(form, text="Address").grid(row=row, column=0, sticky="nw", pady=4)
        self.address = tk.Text(form, height=2, wrap="word", font=("Segoe UI", 10), relief="solid", borderwidth=1)
        self.address.grid(row=row, column=1, sticky="ew", pady=4)
        ttk.Label(form, text="Company logo").grid(row=row+1, column=0, sticky="w", pady=4)
        logos = tk.Frame(form, bg="white")
        logos.grid(row=row+1, column=1, sticky="ew")
        ttk.Button(logos, text="Browse...", command=self.choose_logo).pack(side="left")
        ttk.Button(logos, text="Remove", command=self.clear_logo).pack(side="right")
        self.logo_label = ttk.Label(logos, text="No logo", width=25)
        self.logo_label.pack(side="left", padx=8)
        form.columnconfigure(1, weight=1)
        footer = tk.Frame(self, bg="#f4f7fb", padx=22, pady=8)
        footer.pack(fill="x")
        ttk.Button(footer, text="Preview", command=self.preview).pack(side="left")
        ttk.Button(footer, text="Export files", command=self.export).pack(side="left", padx=8)
        button = ttk.Button(footer, text="Install in Outlook", style="Primary.TButton", command=self.install)
        button.pack(side="right")
        if sys.platform != "win32":
            button.configure(state="disabled")
        self.status = tk.StringVar(value="* Required fields. Outlook installation requires Windows and classic Outlook.")
        tk.Label(self, textvariable=self.status, bg="#f4f7fb", fg="#52657a", font=("Segoe UI", 9), anchor="w", padx=22).pack(fill="x", pady=(0, 10))

    def choose_logo(self):
        path = filedialog.askopenfilename(filetypes=[("Logo images", "*.png *.jpg *.jpeg *.gif")])
        if path:
            self.logo = Path(path)
            self.logo_label.configure(text=self.logo.name[:25])

    def clear_logo(self):
        self.logo = None
        self.logo_label.configure(text="No logo")

    def get_data(self):
        fields = {key: entry.get().strip() for key, entry in self.fields.items()}
        data = SignatureData(**fields, address=self.address.get("1.0", "end-1c").strip(), logo=self.logo)
        data.validate()
        return data

    def preview(self):
        try:
            path = create_preview(self.get_data(), PROJECT_DIR)
            self.status.set(f"Preview created: {path.name}")
        except Exception as exc:
            messagebox.showerror("Preview failed", str(exc))

    def export(self):
        try:
            data = self.get_data()
            folder = filedialog.askdirectory(title="Choose export folder")
            if folder:
                path = write_signature(data, Path(folder), PROJECT_DIR)
                self.status.set(f"Exported: {path.stem} (HTML, TXT, RTF)")
                messagebox.showinfo("Export complete", f"Files saved to:\n{path.parent}")
        except Exception as exc:
            messagebox.showerror("Export failed", str(exc))

    def install(self):
        try:
            data = self.get_data()
            if not messagebox.askokcancel("Install signature", "Close classic Outlook before installing. Create a new local signature?"):
                return
            name = install_signature(data, PROJECT_DIR)
            if data.logo and messagebox.askyesno("Optional Outlook setting", "Enable 'Send Pictures With Document' in your Windows Outlook 16.0 registry settings? This changes a current-user Office setting."):
                try:
                    configure_outlook_picture_embedding()
                except OSError as exc:
                    messagebox.showwarning("Setting not changed", str(exc))
            self.status.set(f"Installed: {name}")
            messagebox.showinfo("Installed", f"Restart classic Outlook and select the signature named:\n{name}\n\nAvailability may depend on your Outlook configuration.")
        except Exception as exc:
            messagebox.showerror("Installation failed", str(exc))

if __name__ == "__main__":
    SignatureApp().mainloop()
