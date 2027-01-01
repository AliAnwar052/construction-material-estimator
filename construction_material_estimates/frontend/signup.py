"""Sign-up screen."""
import tkinter as tk
from tkinter import messagebox, ttk

from frontend.backdrop import Backdrop
from frontend.themes import guarded


class SignupFrame(ttk.Frame):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        Backdrop(self).place(relx=0, rely=0, relwidth=0.56, relheight=1)
        panel = ttk.Frame(self, style="Card.TFrame")
        panel.place(relx=0.56, rely=0, relwidth=0.44, relheight=1)
        card = ttk.Frame(panel, style="Card.TFrame", padding=30)
        card.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(card, text="Create account", style="Title.TLabel", background=app.themes.theme.surface).pack(pady=(0, 4))
        ttk.Label(card, text="Username: 3-20 letters, digits or _   |   Password: 6+ characters",
                  style="CardMuted.TLabel").pack(pady=(0, 12))
        self.vars = {}
        self.role = tk.StringVar(value="buyer")
        roles = tk.Frame(card, bg=app.themes.theme.surface)
        roles.pack(fill="x", pady=(0, 12))
        self.role_buttons = {}
        for column, (value, text) in enumerate((("buyer", "Buyer"), ("seller", "Seller"))):
            button = ttk.Button(roles, text=text, command=lambda v=value: self.choose(v))
            button.grid(row=0, column=column, sticky="ew", padx=2)
            roles.columnconfigure(column, weight=1, uniform="role")
            self.role_buttons[value] = button
        self.seller_boxes = []
        for key, label, secret in (("name", "Full name", False), ("user", "Username", False),
                                   ("pw", "Password", True), ("pw2", "Confirm password", True),
                                   ("shop", "Shop name", False), ("phone", "Phone", False)):
            box = tk.Frame(card, bg=self.app.themes.theme.surface)
            box.pack(fill="x")
            ttk.Label(box, text=label, style="Card.TLabel").pack(anchor="w")
            self.vars[key] = tk.StringVar()
            ttk.Entry(box, textvariable=self.vars[key], show="*" if secret else "", width=34).pack(fill="x", pady=(1, 4))
            if key in ("shop", "phone"):
                self.seller_boxes.append(box)
        self.submit_button = ttk.Button(card, text="Sign up", style="Primary.TButton", command=self.submit)
        self.submit_button.pack(fill="x", pady=(8, 6))
        ttk.Button(card, text="Back to login", command=app.show_login).pack(fill="x")
        self.choose("buyer")
        self.bind_all("<Return>", lambda _e: self.submit() if self.winfo_exists() else None)

    def choose(self, role):
        self.role.set(role)
        for value, button in self.role_buttons.items():
            button.configure(style="Primary.TButton" if value == role else "TButton")
        for box in self.seller_boxes:
            if role == "seller":
                box.pack(fill="x", before=self.submit_button)
            else:
                box.pack_forget()

    @guarded
    def submit(self):
        v = {k: x.get() for k, x in self.vars.items()}
        self.app.ctx.accounts.signup(v["user"], v["pw"], v["pw2"], v["name"],
                                     self.role.get(), v["shop"], v["phone"])
        messagebox.showinfo("Account created", "Your account is ready. Please log in.")
        self.unbind_all("<Return>")
        self.app.show_login()
