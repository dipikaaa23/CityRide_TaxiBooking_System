import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from db_connection import initialize_database, get_connection
from user_account import (
    register_user, login_user, admin_account_exists, create_admin_account
)
from booking_manager import (
    prepare_booking_quote, create_booking, get_customer_bookings, get_all_bookings,
    update_booking, cancel_booking, get_drivers, assign_driver,
    get_driver_trips, assign_waiting_bookings
)



BG = "#F5F6F8"
WHITE = "#FFFFFF"
NAVY = "#172B3A"
BLUE = "#287C78"
TEXT = "#263642"
MUTED = "#78858D"
BORDER = "#E3E8E8"
GREEN = "#27836F"
RED = "#C45F5F"


class CityRideApp:

    def __init__(self, root):
        self.root = root
        self.root.title("CityRide | Taxi Booking System")
        self.root.geometry("1360x860")
        self.root.minsize(1120, 720)
        self.root.configure(bg=BG)
        self.user = None

        self.setup_style()

        ok, message = initialize_database()
        if not ok:
            messagebox.showerror("Database connection", message)
            self.root.destroy()
            return

        # Assign any older pending bookings if drivers are available.
        # This helps bookings made before this update appear on driver dashboards.
        try:
            assign_waiting_bookings()
        except Exception as error:
            messagebox.showwarning("Automatic assignment", str(error))

        # If no admin exists yet, show the admin setup form inside CityRide.
        # This replaces the old terminal-based setup_admin.py process.
        try:
            if admin_account_exists():
                self.show_login()
            else:
                self.show_admin_setup()
        except Exception as error:
            messagebox.showerror("Account setup", str(error))
            self.root.destroy()

    def setup_style(self):
        """Set a consistent modern-light appearance for ttk widgets."""
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background=WHITE,
            foreground=TEXT,
            fieldbackground=WHITE,
            rowheight=43,
            font=("Segoe UI", 10)
        )
        style.configure(
            "Treeview.Heading",
            background="#EEF3F2",
            foreground=NAVY,
            font=("Segoe UI", 10, "bold"),
            padding=13
        )
        style.map(
            "Treeview",
            background=[("selected", "#E3F1EF")],
            foreground=[("selected", TEXT)]
        )

        # These tags give booking statuses a soft colour instead of plain text.
        style.configure("Treeview", font=("Segoe UI", 11))
        style.configure(
            "TCombobox",
            padding=7,
            fieldbackground=WHITE
        )

    def clear(self):
        """Remove all widgets from the main window."""
        for widget in self.root.winfo_children():
            widget.destroy()

    def heading(self, parent, title, subtitle=""):
        tk.Label(
            parent, text=title, bg=BG, fg=NAVY,
            font=("Segoe UI", 25, "bold")
        ).pack(anchor="w", pady=(0, 4))
        if subtitle:
            tk.Label(
                parent, text=subtitle, bg=BG, fg=MUTED,
                font=("Segoe UI", 10)
            ).pack(anchor="w", pady=(0, 20))

    def button(self, parent, text, command, primary=True):
        return tk.Button(
            parent, text=text, command=command,
            bg=BLUE if primary else WHITE,
            fg=WHITE if primary else NAVY,
            activebackground=NAVY,
            activeforeground=WHITE,
            relief="flat", bd=0, padx=18, pady=12,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2"
        )

    def field(self, parent, label, show=None):
        tk.Label(
            parent, text=label, bg=WHITE, fg=TEXT,
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", pady=(10, 5))
        entry = tk.Entry(
            parent, font=("Segoe UI", 11),
            relief="solid", bd=1, highlightthickness=0,
            show=show
        )
        entry.pack(fill="x", ipady=8)
        return entry

    def content_card(self, parent):
        card = tk.Frame(
            parent, bg=WHITE, padx=24, pady=22,
            highlightbackground="#E5EAE8", highlightthickness=1
        )
        card.pack(fill="x", pady=(0, 16))
        return card

    def section_card(self, parent, padx=20, pady=18):
        """Create a white card with a light border."""
        return tk.Frame(
            parent, bg=WHITE, padx=padx, pady=pady,
            highlightbackground="#E5EAE8", highlightthickness=1
        )

    def stat_card(self, parent, title, value, note, accent=BLUE):
        """Display a dashboard statistic inside a white card."""
        card = self.section_card(parent, padx=18, pady=16)
        card.pack(side="left", fill="both", expand=True, padx=(0, 12))
        tk.Frame(card, bg=accent, height=4).pack(fill="x", pady=(0, 12))
        tk.Label(card, text=title.upper(), bg=WHITE, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(card, text=str(value), bg=WHITE, fg=NAVY,
                 font=("Segoe UI", 23, "bold")).pack(anchor="w", pady=(5, 2))
        tk.Label(card, text=note, bg=WHITE, fg=MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w")
        return card

    def small_action(self, parent, title, description, command):
        """Create a clickable shortcut card on a dashboard."""
        card = tk.Frame(
            parent, bg="#F7FAF9", padx=16, pady=14,
            highlightbackground="#E5EAE8", highlightthickness=1
        )
        card.pack(side="left", fill="both", expand=True, padx=(0, 12))
        tk.Label(card, text=title, bg="#F7FAF9", fg=NAVY,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        tk.Label(card, text=description, bg="#F7FAF9", fg=MUTED,
                 font=("Segoe UI", 9), wraplength=210,
                 justify="left").pack(anchor="w", pady=(5, 12))
        tk.Button(
            card, text="OPEN", command=command, bg=BLUE, fg=WHITE,
            activebackground=NAVY, activeforeground=WHITE,
            relief="flat", bd=0, padx=12, pady=7,
            font=("Segoe UI", 8, "bold"), cursor="hand2"
        ).pack(anchor="w")
        return card

    # ---------------------- LOGIN ----------------------------

    def show_login(self):
        """Show the main CityRide login page."""
        self.clear()

        # Colours used on the login page only.
        # The dashboard and booking screens keep their current design.
        cream = "#F5F6F4"
        dark_navy = "#172B3A"
        gold = "#82B9AD"
        soft_text = "#C4D2D2"
        input_bg = "#F7FAF9"
        input_border = "#DCE7E4"

        # Split the window into a brand panel and a login panel.
        page = tk.Frame(self.root, bg=cream)
        page.pack(fill="both", expand=True)

        # LEFT SIDE: CityRide name and service information.
        brand_side = tk.Frame(page, bg=dark_navy, width=440)
        brand_side.pack(side="left", fill="y")
        brand_side.pack_propagate(False)

        tk.Label(
            brand_side, text="CITYRIDE",
            bg=dark_navy, fg="white",
            font=("Segoe UI", 28, "bold")
        ).pack(anchor="w", padx=48, pady=(65, 8))

        tk.Frame(
            brand_side, bg=gold, width=55, height=4
        ).pack(anchor="w", padx=50, pady=(8, 35))

        # Use two labels to create the large welcome heading.
        tk.Label(
            brand_side, text="Your city.",
            bg=dark_navy, fg="white",
            font=("Segoe UI", 35, "bold")
        ).pack(anchor="w", padx=48)

        tk.Label(
            brand_side, text="Your ride.",
            bg=dark_navy, fg=gold,
            font=("Segoe UI", 35, "bold")
        ).pack(anchor="w", padx=48)

        tk.Label(
            brand_side,
            text="A simpler way to plan your journey.",
            bg=dark_navy, fg=soft_text,
            font=("Segoe UI", 12)
        ).pack(anchor="w", padx=50, pady=(16, 34))

        # Show a few useful features of the taxi booking system.
        features = [
            ("01", "Automatic route details",
             "Road distance and estimated journey time."),
            ("02", "Easy booking management",
             "View, update or cancel your bookings."),
            ("03", "One connected system",
             "Separate access for customers, drivers and admins.")
        ]

        for number, title, description in features:
            row = tk.Frame(brand_side, bg=dark_navy)
            row.pack(fill="x", padx=50, pady=12)

            tk.Label(
                row, text=number, bg=dark_navy, fg=gold,
                font=("Segoe UI", 10, "bold")
            ).pack(side="left", anchor="n", padx=(0, 16))

            details = tk.Frame(row, bg=dark_navy)
            details.pack(side="left", fill="x", expand=True)

            tk.Label(
                details, text=title, bg=dark_navy, fg="white",
                font=("Segoe UI", 11, "bold")
            ).pack(anchor="w")

            tk.Label(
                details, text=description, bg=dark_navy, fg=soft_text,
                font=("Segoe UI", 9), wraplength=270, justify="left"
            ).pack(anchor="w", pady=(4, 0))

        tk.Label(
            brand_side, text="CITYRIDE  |  SMARTER JOURNEYS",
            bg=dark_navy, fg="#91A4B8",
            font=("Segoe UI", 8, "bold")
        ).pack(side="bottom", anchor="w", padx=50, pady=27)

        # RIGHT SIDE: Login form on a warm, light background.
        login_side = tk.Frame(page, bg=cream)
        login_side.pack(side="left", fill="both", expand=True)

        card = tk.Frame(
            login_side, bg="white",
            highlightbackground="#E7E4DD", highlightthickness=1
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=490)

        form = tk.Frame(card, bg="white")
        form.pack(fill="both", padx=42, pady=38)

        tk.Label(
            form, text="Welcome back",
            bg="white", fg=dark_navy,
            font=("Segoe UI", 25, "bold")
        ).pack(anchor="w")

        tk.Label(
            form, text="Sign in to your customer, driver or admin account.",
            bg="white", fg="#7A8795",
            font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(7, 27))

        # This small helper creates matching username and password fields.
        def make_login_field(label, hide_text=False):
            tk.Label(
                form, text=label, bg="white", fg="#34465A",
                font=("Segoe UI", 9, "bold")
            ).pack(anchor="w", pady=(0, 8))

            box = tk.Frame(
                form, bg=input_bg,
                highlightbackground=input_border,
                highlightthickness=1
            )
            box.pack(fill="x", pady=(0, 19))

            entry = tk.Entry(
                box, bg=input_bg, fg="#26384B",
                insertbackground=dark_navy,
                relief="flat", bd=0,
                font=("Segoe UI", 11),
                show="*" if hide_text else ""
            )
            entry.pack(fill="x", padx=13, ipady=11)
            return entry

        username = make_login_field("USERNAME")
        password = make_login_field("PASSWORD", hide_text=True)

        # Let the user choose whether to show or hide their password.
        password_is_visible = False

        def toggle_password():
            nonlocal password_is_visible
            password_is_visible = not password_is_visible

            if password_is_visible:
                password.config(show="")
                show_password_button.config(text="HIDE")
            else:
                password.config(show="*")
                show_password_button.config(text="SHOW")

        show_password_button = tk.Button(
            form, text="SHOW", command=toggle_password,
            bg="white", fg="#287C78",
            activebackground="white", activeforeground=dark_navy,
            relief="flat", bd=0,
            font=("Segoe UI", 8, "bold"), cursor="hand2"
        )
        show_password_button.pack(anchor="e", pady=(0, 8))

        def do_login():
            """Check the entered details and open the user's dashboard."""
            entered_username = username.get().strip()
            entered_password = password.get()

            if not entered_username or not entered_password:
                messagebox.showwarning(
                    "Missing details",
                    "Please enter your username and password."
                )
                return

            try:
                # Check the username and password using the existing login function.
                user = login_user(entered_username, entered_password)

                if not user:
                    messagebox.showerror(
                        "Login failed",
                        "The username or password is incorrect."
                    )
                    return

                # Store the signed-in user and open their dashboard.
                self.user = user
                self.show_dashboard()

            except Exception as error:
                messagebox.showerror("Login error", str(error))

        # Main sign-in button.
        tk.Button(
            form, text="SIGN IN", command=do_login,
            bg=dark_navy, fg="white",
            activebackground="#294866", activeforeground="white",
            relief="flat", bd=0,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2", pady=13
        ).pack(fill="x", pady=(7, 18))

        # Pressing Enter also submits the login form.
        username.bind("<Return>", lambda event: do_login())
        password.bind("<Return>", lambda event: do_login())

        # A divider separates login from the registration options.
        tk.Frame(form, bg="#E9EDF1", height=1).pack(fill="x", pady=(2, 18))

        tk.Label(
            form, text="NEW TO CITYRIDE?",
            bg="white", fg="#8793A0",
            font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", pady=(0, 12))

        # Keep the existing registration functions and account system.
        tk.Button(
            form, text="CREATE CUSTOMER ACCOUNT",
            command=lambda: self.show_register("customer"),
            bg="#EAF3F0", fg=dark_navy,
            activebackground="#DDECE7", activeforeground=dark_navy,
            relief="flat", bd=0,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2", pady=11
        ).pack(fill="x")

        tk.Button(
            form, text="REGISTER AS A DRIVER",
            command=lambda: self.show_register("driver"),
            bg="white", fg="#287C78",
            activebackground="#F8F6F1", activeforeground=dark_navy,
            relief="flat", bd=0,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2", pady=10
        ).pack(fill="x", pady=(5, 0))

    # ------------------- FIRST ADMIN SETUP --------------------

    def show_admin_setup(self):
        """Show a one-time admin account form inside the main application."""
        self.clear()
        self.root.title("CityRide | Create Administrator")

        background = tk.Frame(self.root, bg=BG)
        background.pack(fill="both", expand=True)

        card = tk.Frame(
            background, bg=WHITE, padx=42, pady=34,
            highlightbackground="#E5EAE8", highlightthickness=1
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=500)

        tk.Label(
            card, text="CITYRIDE", bg=WHITE, fg=NAVY,
            font=("Segoe UI", 25, "bold")
        ).pack(anchor="w")
        tk.Label(
            card, text="Create your administrator account",
            bg=WHITE, fg=NAVY, font=("Segoe UI", 17, "bold")
        ).pack(anchor="w", pady=(18, 5))
        tk.Label(
            card,
            text="This one-time setup is completed inside the app. You will use these details to access the admin dashboard.",
            bg=WHITE, fg=MUTED, wraplength=400, justify="left",
            font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(0, 12))

        name = self.field(card, "ADMIN FULL NAME")
        username = self.field(card, "ADMIN USERNAME")
        password = self.field(card, "PASSWORD", show="*")
        confirm = self.field(card, "CONFIRM PASSWORD", show="*")

        def save_admin():
            if password.get() != confirm.get():
                messagebox.showerror("Admin setup", "Passwords do not match.")
                return

            try:
                ok, message = create_admin_account(
                    name.get(), username.get(), password.get()
                )
                if ok:
                    messagebox.showinfo("Admin setup", message)
                    self.show_login()
                else:
                    messagebox.showerror("Admin setup", message)
            except Exception as error:
                messagebox.showerror("Admin setup error", str(error))

        self.button(card, "CREATE ADMIN ACCOUNT", save_admin).pack(fill="x", pady=(22, 8))

    # -------------------- REGISTRATION -----------------------

    def show_register(self, role):
        self.clear()
        card = tk.Frame(
            self.root, bg=WHITE, padx=36, pady=26,
            highlightbackground="#E5EAE8", highlightthickness=1
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=500)

        tk.Label(
            card, text=f"{role.title()} Registration",
            bg=WHITE, fg=NAVY, font=("Segoe UI", 24, "bold")
        ).pack(anchor="w", pady=(0, 8))

        name = self.field(card, "FULL NAME")
        username = self.field(card, "USERNAME")
        password = self.field(card, "PASSWORD", show="*")
        confirm = self.field(card, "CONFIRM PASSWORD", show="*")
        phone = self.field(card, "PHONE")
        email = self.field(card, "GMAIL ADDRESS")

        def submit():
            if password.get() != confirm.get():
                messagebox.showerror("Registration", "Passwords do not match.")
                return
            try:
                ok, message = register_user(
                    name.get(), username.get(), password.get(),
                    phone.get(), email.get(), role
                )
                if ok:
                    messagebox.showinfo("Registration", message)
                    self.show_login()
                else:
                    messagebox.showerror("Registration", message)
            except Exception as error:
                messagebox.showerror("Registration error", str(error))

        self.button(card, "CREATE ACCOUNT", submit).pack(fill="x", pady=(20, 8))
        self.button(card, "BACK TO LOGIN", self.show_login, False).pack(fill="x")

    # ---------------------- DASHBOARD ------------------------

    def show_dashboard(self):
        """Build the sidebar and open the correct dashboard for the user."""
        self.clear()

        # The sidebar remains visible while the user changes pages.
        sidebar = tk.Frame(self.root, bg=NAVY, width=252)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="CITYRIDE", bg=NAVY, fg=WHITE,
                 font=("Segoe UI", 22, "bold")).pack(pady=(30, 5))
        tk.Label(sidebar, text="SMARTER JOURNEYS", bg=NAVY,
                 fg="#AFC4DA", font=("Segoe UI", 8, "bold")).pack(pady=(0, 28))
        tk.Label(sidebar, text=self.user["full_name"], bg=NAVY, fg=WHITE,
                 font=("Segoe UI", 11, "bold"), wraplength=195).pack(pady=3)
        tk.Label(sidebar, text=self.user["role"].upper(), bg=NAVY,
                 fg="#C5D3E2", font=("Segoe UI", 9)).pack(pady=(0, 30))

        # All page content is displayed inside this frame.
        self.content = tk.Frame(self.root, bg=BG, padx=34, pady=30)
        self.content.pack(side="left", fill="both", expand=True)

        role = self.user["role"]
        if role == "customer":
            self.nav_button(sidebar, "⌂   Dashboard", self.customer_home)
            self.nav_button(sidebar, "＋   Book a ride", self.customer_book)
            self.nav_button(sidebar, "▤   My bookings", self.customer_bookings)
            self.nav_button(sidebar, "◷   Ride history", self.customer_history)
            self.nav_button(sidebar, "♙   My profile", self.my_profile)
            self.customer_home()
        elif role == "driver":
            self.nav_button(sidebar, "⌂   Dashboard", self.driver_home)
            self.nav_button(sidebar, "▤   My trips", self.driver_trips)
            self.nav_button(sidebar, "◷   Trip history", self.driver_history)
            self.nav_button(sidebar, "♙   My profile", self.my_profile)
            self.driver_home()
        elif role == "admin":
            self.nav_button(sidebar, "⌂   Dashboard", self.admin_home)
            self.nav_button(sidebar, "▤   All bookings", self.admin_bookings)
            self.nav_button(sidebar, "♙   Drivers", self.admin_drivers)
            self.nav_button(sidebar, "☷   Manage users", self.admin_users)
            self.admin_home()

        # Keep the logout action at the bottom of the sidebar.
        tk.Button(
            sidebar, text="LOG OUT", command=self.logout,
            bg="#244653", fg=WHITE, activebackground="#32635F",
            activeforeground=WHITE, relief="flat", bd=0,
            font=("Segoe UI", 9, "bold"), cursor="hand2", pady=13
        ).pack(side="bottom", fill="x", padx=16, pady=20)

    def nav_button(self, parent, text, command):
        """Create a navigation button with consistent sidebar styling."""
        button = tk.Button(
            parent, text=text, command=command,
            bg=NAVY, fg="#EAF1F8", activebackground="#28504F",
            activeforeground=WHITE, relief="flat", bd=0,
            anchor="w", padx=20, pady=13,
            font=("Segoe UI", 10, "bold"), cursor="hand2"
        )
        button.pack(fill="x", padx=12, pady=3)
        return button

    def logout(self):
        """Ask for confirmation before returning to the login screen."""
        if messagebox.askyesno("Log out", "Are you sure you want to log out?"):
            self.user = None
            self.show_login()

    def customer_home(self):
        """Show customer welcome information, statistics and shortcuts."""
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(
            self.content, f'Welcome back, {self.user["full_name"].split()[0]}!',
            "Your next journey starts with CityRide."
        )

        # A dark welcome banner creates a clear visual starting point.
        banner = tk.Frame(self.content, bg=NAVY, padx=24, pady=22)
        banner.pack(fill="x", pady=(0, 20))
        tk.Label(
            banner, text="TRAVEL COMFORTABLY. ARRIVE CONFIDENTLY.",
            bg=NAVY, fg=WHITE, font=("Segoe UI", 16, "bold")
        ).pack(anchor="w")
        tk.Label(
            banner,
            text="Book a ride and let CityRide calculate your road distance and journey time.",
            bg=NAVY, fg="#D7E4F0", font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(7, 0))

        # Get the customer's bookings to calculate the dashboard totals.
        try:
            bookings = get_customer_bookings(self.user["user_id"])
        except Exception as error:
            bookings = []
            messagebox.showerror("Dashboard error", str(error))

        total = len(bookings)
        pending = sum(1 for row in bookings if row.get("status") == "Pending")
        completed = sum(1 for row in bookings if row.get("status") == "Completed")

        stats = tk.Frame(self.content, bg=BG)
        stats.pack(fill="x", pady=(0, 22))
        self.stat_card(stats, "Total bookings", total, "All your journeys", BLUE)
        self.stat_card(stats, "Pending", pending, "Waiting for confirmation", "#D99A28")
        self.stat_card(stats, "Completed", completed, "Finished journeys", GREEN)

        tk.Label(self.content, text="QUICK ACTIONS", bg=BG, fg=NAVY,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 12))
        actions = tk.Frame(self.content, bg=BG)
        actions.pack(fill="x")
        self.small_action(
            actions, "Book a new ride",
            "Enter your pickup and destination to calculate your route.",
            self.customer_book
        )
        self.small_action(
            actions, "View my bookings",
            "Review journeys, update eligible bookings or cancel them.",
            self.customer_bookings
        )

        tk.Label(self.content, text="RECENT BOOKINGS", bg=BG, fg=NAVY,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(24, 10))
        recent_card = self.section_card(self.content, padx=14, pady=10)
        recent_card.pack(fill="both", expand=True)

        recent = ttk.Treeview(
            recent_card, columns=("id", "route", "date", "status"),
            show="headings", height=4
        )
        # Colour the status text in the recent-bookings preview.
        recent.tag_configure("Pending", foreground="#A66B13")
        recent.tag_configure("Confirmed", foreground="#28659A")
        recent.tag_configure("Completed", foreground="#16845B")
        recent.tag_configure("Cancelled", foreground="#B84A4A")
        for column, heading in (
            ("id", "Booking ID"), ("route", "Journey"),
            ("date", "Date & time"), ("status", "Status")
        ):
            recent.heading(column, text=heading)
        recent.column("id", width=90, anchor="center")
        recent.column("route", width=300)
        recent.column("date", width=170)
        recent.column("status", width=120, anchor="center")
        recent.pack(fill="both", expand=True)

        for row in bookings[:5]:
            recent.insert("", "end", values=(
                row["booking_id"],
                f'{row["pickup"]}  →  {row["dropoff"]}',
                row["journey_start"].strftime("%Y-%m-%d %H:%M"),
                row["status"]
            ), tags=(row["status"],))

        if not bookings:
            tk.Label(
                recent_card, text="You have not booked a ride yet.",
                bg=WHITE, fg=MUTED, font=("Segoe UI", 9)
            ).pack(anchor="w", pady=(8, 0))

    def driver_home(self):
        """Show a driver welcome page and assigned-trip total."""
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(
            self.content, f'Hello, {self.user["full_name"].split()[0]}!',
            "Here is a quick overview of your assigned journeys."
        )
        try:
            trips = get_driver_trips(self.user["user_id"])
        except Exception as error:
            trips = []
            messagebox.showerror("Dashboard error", str(error))

        banner = tk.Frame(self.content, bg=NAVY, padx=24, pady=22)
        banner.pack(fill="x", pady=(0, 20))
        tk.Label(
            banner, text="YOUR JOURNEYS, ALL IN ONE PLACE",
            bg=NAVY, fg=WHITE, font=("Segoe UI", 15, "bold")
        ).pack(anchor="w")
        tk.Label(
            banner, text="Check your assigned trips and customer details.",
            bg=NAVY, fg="#D7E4F0", font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(7, 0))

        stats = tk.Frame(self.content, bg=BG)
        stats.pack(fill="x", pady=(0, 22))
        self.stat_card(stats, "Assigned trips", len(trips),
                       "Trips assigned to you", BLUE)
        self.small_action(
            self.content, "View my trips",
            "See pickup locations, destinations and customer contact details.",
            self.driver_trips
        )

    def admin_home(self):
        """Show administrator totals and shortcuts to management pages."""
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(
            self.content, "Admin dashboard",
            "Manage CityRide bookings and registered drivers."
        )
        try:
            bookings = get_all_bookings()
            drivers = get_drivers()
        except Exception as error:
            bookings, drivers = [], []
            messagebox.showerror("Dashboard error", str(error))

        pending = sum(1 for row in bookings if row.get("status") == "Pending")
        banner = tk.Frame(self.content, bg=NAVY, padx=24, pady=22)
        banner.pack(fill="x", pady=(0, 20))
        tk.Label(
            banner, text="CITYRIDE CONTROL CENTRE",
            bg=NAVY, fg=WHITE, font=("Segoe UI", 16, "bold")
        ).pack(anchor="w")
        tk.Label(
            banner, text="Review bookings and assign available drivers.",
            bg=NAVY, fg="#D7E4F0", font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(7, 0))

        stats = tk.Frame(self.content, bg=BG)
        stats.pack(fill="x", pady=(0, 22))
        self.stat_card(stats, "Total bookings", len(bookings),
                       "All customer bookings", BLUE)
        self.stat_card(stats, "Pending", pending,
                       "Awaiting driver assignment", "#D99A28")
        self.stat_card(stats, "Drivers", len(drivers),
                       "Registered driver accounts", GREEN)

        tk.Label(self.content, text="MANAGEMENT", bg=BG, fg=NAVY,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 12))
        actions = tk.Frame(self.content, bg=BG)
        actions.pack(fill="x")
        self.small_action(
            actions, "Manage bookings",
            "Review bookings and assign registered drivers.",
            self.admin_bookings
        )
        self.small_action(
            actions, "View drivers",
            "Review the drivers registered with CityRide.",
            self.admin_drivers
        )

    # ------------------------ TABLES --------------------------

    def make_table(self, parent, columns, headings):
        frame = tk.Frame(parent, bg=BG)
        frame.pack(fill="both", expand=True)

        tree = ttk.Treeview(frame, columns=columns, show="headings")
        tree.tag_configure("Pending", foreground="#A66B13")
        tree.tag_configure("Confirmed", foreground="#28659A")
        tree.tag_configure("Completed", foreground="#16845B")
        tree.tag_configure("Cancelled", foreground="#B84A4A")
        for column, heading in zip(columns, headings):
            tree.heading(column, text=heading)
            tree.column(column, width=125, anchor="w")

        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return tree

    def add_booking_filters(self, parent, tree):
        """Add simple text search and status filtering above a booking table."""
        bar = tk.Frame(parent, bg=BG)
        # Put the filter controls above the table, not underneath it.
        bar.pack(fill="x", pady=(0, 12), before=tree.master)

        tk.Label(bar, text="SEARCH", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 8))
        search_text = tk.StringVar()
        search_box = tk.Entry(
            bar, textvariable=search_text, font=("Segoe UI", 11),
            relief="solid", bd=1, width=28
        )
        search_box.pack(side="left", ipady=6)

        tk.Label(bar, text="STATUS", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=(18, 8))
        status_choice = tk.StringVar(value="All")
        status_box = ttk.Combobox(
            bar, textvariable=status_choice, state="readonly", width=14,
            values=("All", "Pending", "Confirmed", "Completed", "Cancelled")
        )
        status_box.pack(side="left", ipady=4)

        # Keep a copy of the original table rows so filters can be cleared.
        all_rows = []
        for item in tree.get_children():
            all_rows.append((tree.item(item, "values"), tree.item(item, "tags")))

        def apply_filter(*args):
            phrase = search_text.get().strip().lower()
            wanted_status = status_choice.get()

            # Remove the currently visible rows before adding matching rows.
            for item in tree.get_children():
                tree.delete(item)

            for values, tags in all_rows:
                row_text = " ".join(str(value) for value in values).lower()
                row_status = str(values[-1]) if values else ""
                matches_text = phrase in row_text
                matches_status = wanted_status == "All" or row_status == wanted_status

                if matches_text and matches_status:
                    tree.insert("", "end", values=values, tags=tags)

        search_text.trace_add("write", apply_filter)
        status_box.bind("<<ComboboxSelected>>", apply_filter)
        return bar

    # -------------------- CUSTOMER BOOKING -------------------

    def customer_book(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(
            self.content, "Book your ride",
            "Enter your locations. CityRide will calculate the road distance and journey time."
        )
        form = self.content_card(self.content)

        pickup = self.field(form, "PICKUP LOCATION")
        dropoff = self.field(form, "DESTINATION")

        date = self.field(form, "PICKUP DATE (YYYY-MM-DD)")
        date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        pickup_time = self.field(form, "PICKUP TIME (24-HOUR HH:MM)")
        pickup_time.insert(0, "10:00")

        tk.Label(
            form,
            text="Distance and estimated driving time are calculated automatically. "
                 "A 30-minute allowance is added for driver scheduling.",
            bg=WHITE, fg=MUTED, wraplength=760, justify="left",
            font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(16, 8))

        def submit():
            if not pickup.get().strip() or not dropoff.get().strip():
                messagebox.showwarning("Missing locations", "Enter pickup and destination.")
                return

            # Route lookup may take a few seconds because it uses the internet.
            # First calculate a quote only; do not save a booking yet.
            self.root.config(cursor="watch")
            self.root.update_idletasks()
            try:
                quote = prepare_booking_quote(
                    pickup.get(), dropoff.get(),
                    date.get(), pickup_time.get()
                )

                # Show the estimated fare and ask the customer to accept it.
                # Choosing No closes this prompt without creating a booking.

                # FIXED: Use \n to create actual line breaks in the popup.
                fare_details = (
                    "Please review your journey before confirming.\n\n"
                    f"Pickup: {quote['pickup']}\n"
                    f"Destination: {quote['dropoff']}\n"
                    f"Date & time: {quote['journey_start'].strftime('%Y-%m-%d %H:%M')}\n"
                    f"Road distance: {quote['distance_km']:.2f} km\n"
                    f"Estimated driving time: {quote['estimated_minutes']} minutes\n\n"
                    f"ESTIMATED FARE: Rs. {quote['fare']:.2f}\n\n"
                    "Do you accept this estimated fare and want to book this ride?"
                )

                accepted = messagebox.askyesno(
                    "Review and accept fare", fare_details
                )

                if not accepted:
                    messagebox.showinfo(
                        "Booking not created",
                        "You declined the fare. No booking has been created."
                    )
                    return

                # Save the same quote the customer accepted. The route is
                # not recalculated, so the confirmed fare cannot unexpectedly change.
                ok, message = create_booking(
                    self.user["user_id"],
                    quote["pickup"], quote["dropoff"],
                    date.get(), pickup_time.get(),
                    route_quote=quote
                )

                (messagebox.showinfo if ok else messagebox.showerror)(
                    "CityRide booking", message
                )
                if ok:
                    self.customer_bookings()

            except Exception as error:
                messagebox.showerror("Booking error", str(error))
            finally:
                self.root.config(cursor="")

        self.button(form, "CALCULATE ROUTE & BOOK", submit).pack(anchor="w", pady=(18, 0))

    # -------------------- CUSTOMER BOOKINGS -------------------

    def customer_bookings(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(self.content, "My bookings", "Review, update or cancel your journeys.")

        tree = self.make_table(
            self.content,
            ("id", "pickup", "dropoff", "start", "distance", "fare", "duration", "driver", "status"),
            ("ID", "Pickup", "Destination", "Date & time", "Km", "Fare (Rs.)", "Minutes", "Driver", "Status")
        )

        try:
            rows = get_customer_bookings(self.user["user_id"])
            for row in rows:
                start = row["journey_start"].strftime("%Y-%m-%d %H:%M")
                tree.insert("", "end", values=(
                    row["booking_id"], row["pickup"], row["dropoff"], start,
                    row.get("distance_km") or "—", row.get("fare") or "—",
                    row["estimated_minutes"], row["driver_name"] or "Not assigned", row["status"]
                ), tags=(row["status"],))
        except Exception as error:
            messagebox.showerror("Error", str(error))

        # Let customers quickly find a booking by location, date or status.
        self.add_booking_filters(self.content, tree)

        actions = tk.Frame(self.content, bg=BG)
        actions.pack(anchor="w", pady=14)

        def selected_values():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Select booking", "Select a booking first.")
                return None
            return tree.item(selection[0])["values"]

        self.button(
            actions, "UPDATE SELECTED",
            lambda: self.update_selected(tree, selected_values)
        ).pack(side="left", padx=(0, 8))
        self.button(
            actions, "CANCEL SELECTED",
            lambda: self.cancel_selected(selected_values), False
        ).pack(side="left")

    def update_selected(self, tree, get_values):
        values = get_values()
        if values is None:
            return
        if values[8] != "Pending" or values[7] != "Not assigned":
            messagebox.showwarning(
                "Cannot update", "Only unassigned pending bookings can be updated."
            )
            return

        win = tk.Toplevel(self.root)
        win.title("Update booking")
        win.geometry("430x430")
        win.configure(bg=WHITE)
        panel = tk.Frame(win, bg=WHITE, padx=24, pady=20)
        panel.pack(fill="both", expand=True)

        p = self.field(panel, "PICKUP LOCATION")
        p.insert(0, values[1])
        d = self.field(panel, "DESTINATION")
        d.insert(0, values[2])

        date_text, time_text = values[3].split()
        date = self.field(panel, "DATE (YYYY-MM-DD)")
        date.insert(0, date_text)
        time = self.field(panel, "TIME (HH:MM)")
        time.insert(0, time_text)

        def save():
            self.root.config(cursor="watch")
            self.root.update_idletasks()
            try:
                ok, msg = update_booking(
                    values[0], self.user["user_id"],
                    p.get(), d.get(), date.get(), time.get()
                )
                (messagebox.showinfo if ok else messagebox.showerror)("Update", msg)
                if ok:
                    win.destroy()
                    self.customer_bookings()
            finally:
                self.root.config(cursor="")

        self.button(panel, "RECALCULATE & SAVE", save).pack(fill="x", pady=20)

    def cancel_selected(self, get_values):
        values = get_values()
        if values is None:
            return
        if not messagebox.askyesno("Cancel booking", "Cancel this booking?"):
            return
        try:
            ok, msg = cancel_booking(values[0], self.user["user_id"])
            (messagebox.showinfo if ok else messagebox.showerror)("Cancellation", msg)
            self.customer_bookings()
        except Exception as error:
            messagebox.showerror("Cancellation error", str(error))

    # ------------------- PROFILE & HISTORY --------------------

    def my_profile(self):
        """Display the signed-in user's saved account information."""
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(self.content, "My profile", "Your CityRide account information.")
        card = self.section_card(self.content, padx=28, pady=26)
        card.pack(fill="x", anchor="n")

        profile_fields = [
            ("FULL NAME", self.user.get("full_name", "")),
            ("USERNAME", self.user.get("username", "")),
            ("EMAIL ADDRESS", self.user.get("email") or "Not provided"),
            ("PHONE NUMBER", self.user.get("phone") or "Not provided"),
            ("ACCOUNT ROLE", str(self.user.get("role", "")).title()),
            ("USER ID", self.user.get("user_id", "")),
        ]
        for label, value in profile_fields:
            tk.Label(card, text=label, bg=WHITE, fg=MUTED,
                     font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(8, 2))
            tk.Label(card, text=str(value), bg=WHITE, fg=NAVY,
                     font=("Segoe UI", 12)).pack(anchor="w", pady=(0, 8))
            ttk.Separator(card, orient="horizontal").pack(fill="x", pady=3)

        tk.Label(
            self.content,
            text="For account security, passwords are never displayed on this page.",
            bg=BG, fg=MUTED, font=("Segoe UI", 9)
        ).pack(anchor="w", pady=12)

    def customer_history(self):
        """Show completed and cancelled bookings for the signed-in customer."""
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(self.content, "Ride history", "Your completed and cancelled journeys.")
        tree = self.make_table(
            self.content,
            ("id", "pickup", "dropoff", "start", "distance", "fare", "status"),
            ("ID", "Pickup", "Destination", "Date & time", "Km", "Fare (Rs.)", "Status")
        )
        try:
            rows = get_customer_bookings(self.user["user_id"])
            history = [row for row in rows if row.get("status") in ("Completed", "Cancelled")]
            for row in history:
                tree.insert("", "end", values=(
                    row["booking_id"], row["pickup"], row["dropoff"],
                    row["journey_start"].strftime("%Y-%m-%d %H:%M"),
                    row.get("distance_km") or "—", row.get("fare") or "—",
                    row["status"]
                ), tags=(row["status"],))
            if not history:
                tk.Label(self.content, text="No completed or cancelled rides yet.",
                         bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=12)
        except Exception as error:
            messagebox.showerror("Ride history", str(error))

    def driver_history(self):
        """Show completed and cancelled trips previously assigned to this driver."""
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(self.content, "Trip history", "Your previous assigned trips.")
        tree = self.make_table(
            self.content,
            ("id", "customer", "pickup", "dropoff", "start", "distance", "fare", "status"),
            ("ID", "Customer", "Pickup", "Destination", "Start", "Km", "Fare (Rs.)", "Status")
        )
        connection = None
        cursor = None
        try:
            connection = get_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT b.booking_id, c.full_name AS customer_name,
                       b.pickup, b.dropoff, b.journey_start,
                       b.distance_km, b.fare, b.status
                FROM bookings b
                JOIN users c ON b.customer_id = c.user_id
                WHERE b.driver_id = %s
                  AND b.status IN ('Completed', 'Cancelled')
                ORDER BY b.journey_start DESC
            """, (self.user["user_id"],))
            rows = cursor.fetchall()
            for row in rows:
                tree.insert("", "end", values=(
                    row["booking_id"], row["customer_name"], row["pickup"],
                    row["dropoff"], row["journey_start"].strftime("%Y-%m-%d %H:%M"),
                    row.get("distance_km") or "—", row.get("fare") or "—", row["status"]
                ), tags=(row["status"],))
            if not rows:
                tk.Label(self.content, text="No previous trips found.",
                         bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=12)
        except Exception as error:
            messagebox.showerror("Trip history", str(error))
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    # ----------------------- DRIVER ---------------------------

    def driver_trips(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(self.content, "My assigned trips", "Your confirmed and upcoming journeys.")
        tree = self.make_table(
            self.content,
            ("id", "customer", "pickup", "dropoff", "start", "distance", "fare", "duration", "phone"),
            ("Booking", "Customer", "Pickup", "Destination", "Start", "Km", "Fare (Rs.)", "Minutes", "Phone")
        )
        try:
            for row in get_driver_trips(self.user["user_id"]):
                tree.insert("", "end", values=(
                    row["booking_id"], row["customer_name"], row["pickup"],
                    row["dropoff"], row["journey_start"].strftime("%Y-%m-%d %H:%M"),
                    row.get("distance_km") or "—", row.get("fare") or "—",
                    row["estimated_minutes"], row["customer_phone"] or ""
                ))
        except Exception as error:
            messagebox.showerror("Error", str(error))

    # ------------------------ ADMIN ----------------------------

    def admin_bookings(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(self.content, "Booking management", "Review bookings and assign available drivers.")
        tree = self.make_table(
            self.content,
            ("id", "customer", "pickup", "dropoff", "start", "distance", "fare", "duration", "driver", "status"),
            ("ID", "Customer", "Pickup", "Destination", "Start", "Km", "Fare (Rs.)", "Minutes", "Driver", "Status")
        )
        try:
            for row in get_all_bookings():
                tree.insert("", "end", values=(
                    row["booking_id"], row["customer_name"], row["pickup"],
                    row["dropoff"], row["journey_start"].strftime("%Y-%m-%d %H:%M"),
                    row.get("distance_km") or "—", row.get("fare") or "—",
                    row["estimated_minutes"], row["driver_name"] or "Unassigned", row["status"]
                ), tags=(row["status"],))
        except Exception as error:
            messagebox.showerror("Error", str(error))

        # Admin can search across customers, locations and booking statuses.
        self.add_booking_filters(self.content, tree)

        actions = tk.Frame(self.content, bg=BG)
        actions.pack(anchor="w", pady=14)

        def assign_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Select booking", "Select a booking first.")
                return
            values = tree.item(selection[0])["values"]
            self.assign_window(values[0])

        self.button(actions, "ASSIGN DRIVER", assign_selected).pack(anchor="w")

    def assign_window(self, booking_id):
        try:
            drivers = get_drivers()
        except Exception as error:
            messagebox.showerror("Error", str(error))
            return

        if not drivers:
            messagebox.showwarning("No drivers", "No driver accounts are registered.")
            return

        win = tk.Toplevel(self.root)
        win.title("Assign driver")
        win.geometry("420x240")
        win.configure(bg=WHITE)
        panel = tk.Frame(win, bg=WHITE, padx=24, pady=22)
        panel.pack(fill="both", expand=True)

        tk.Label(
            panel, text=f"Assign driver to booking #{booking_id}",
            bg=WHITE, fg=NAVY, font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", pady=8)

        choices = {
            f'{driver["full_name"]} ({driver["username"]})': driver["user_id"]
            for driver in drivers
        }
        selected = tk.StringVar(value=list(choices.keys())[0])
        ttk.Combobox(
            panel, textvariable=selected,
            values=list(choices.keys()), state="readonly"
        ).pack(fill="x", pady=12)

        def save():
            try:
                ok, msg = assign_driver(booking_id, choices[selected.get()])
                (messagebox.showinfo if ok else messagebox.showerror)(
                    "Driver assignment", msg
                )
                if ok:
                    win.destroy()
                    self.admin_bookings()
            except Exception as error:
                messagebox.showerror("Assignment error", str(error))

        self.button(panel, "CONFIRM ASSIGNMENT", save).pack(fill="x", pady=8)

    def admin_users(self):
        """Allow the administrator to view registered accounts by role."""
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(self.content, "Manage users", "View registered CityRide customer, driver and admin accounts.")
        tree = self.make_table(
            self.content,
            ("id", "name", "username", "email", "phone", "role", "created"),
            ("User ID", "Full name", "Username", "Email", "Phone", "Role", "Created")
        )
        connection = None
        cursor = None
        try:
            connection = get_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT user_id, full_name, username, email, phone, role, created_at
                FROM users ORDER BY created_at DESC
            """)
            rows = cursor.fetchall()
            for row in rows:
                created = row["created_at"].strftime("%Y-%m-%d") if row.get("created_at") else "—"
                tree.insert("", "end", values=(
                    row["user_id"], row["full_name"], row["username"],
                    row.get("email") or "—", row.get("phone") or "—",
                    row["role"].title(), created
                ))
            tk.Label(self.content, text=f"Registered accounts: {len(rows)}",
                     bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=10)
        except Exception as error:
            messagebox.showerror("Manage users", str(error))
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def admin_drivers(self):
        for widget in self.content.winfo_children():
            widget.destroy()

        self.heading(self.content, "Registered drivers", "Drivers who have created an account.")
        tree = self.make_table(
            self.content, ("id", "name", "username", "phone"),
            ("ID", "Full name", "Username", "Phone")
        )
        try:
            for driver in get_drivers():
                tree.insert("", "end", values=(
                    driver["user_id"], driver["full_name"],
                    driver["username"], driver["phone"] or ""
                ))
        except Exception as error:
            messagebox.showerror("Error", str(error))


def main():
    """Create the window and start Tkinter's event loop."""
    # Tk() creates the main application window.
    root = tk.Tk()
    CityRideApp(root)

    # mainloop() keeps the window open and listens for user actions.
    root.mainloop()


if __name__ == "__main__":
    main()


    