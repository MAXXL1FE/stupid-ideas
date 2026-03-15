import random
import tkinter as tk
from tkinter import ttk, messagebox


# -----------------------------
# Simulation logic
# -----------------------------
def tri(a, mode, c):
    return random.triangular(a, c, mode)


def interarrival_minutes(rate_per_hour):
    rate_per_min = rate_per_hour / 60.0
    return random.expovariate(rate_per_min)


def next_available(slots):
    idx = min(range(len(slots)), key=lambda i: slots[i])
    return idx, slots[idx]


def run_simulation(params):
    random.seed(int(params["seed"]))

    arrival_time = float(params["arrival_time"])
    checkin_rate = float(params["checkin_rate"])
    security_rate = float(params["security_rate"])
    simulation_time_minutes = float(params["simulation_time"])

    checkin_counters = int(params["checkin_servers"])
    security_servers = int(params["security_servers"])
    checkout_desks = int(params["checkout_desks"])
    number_of_passengers = int(params["number_of_passengers"])

    arrival_rate_per_hour = 60.0 / arrival_time if arrival_time > 0 else 60.0

    checkin_min = max(0.1, checkin_rate * 0.5)
    checkin_mode = max(0.1, checkin_rate)
    checkin_max = max(0.1, checkin_rate * 1.5)

    security_min = max(0.1, security_rate * 0.5)
    security_mode = max(0.1, security_rate)
    security_max = max(0.1, security_rate * 1.5)

    checkout_min = float(params["checkout_min"])
    checkout_mode = float(params["checkout_mode"])
    checkout_max = float(params["checkout_max"])

    boarding_opens = float(params["boarding_opens"])
    boarding_closes = float(params["boarding_closes"])
    p_needs_checkin = float(params["p_needs_checkin"])

    wait_times = []
    system_times = []
    arrival_times = []
    departure_times = []
    processed_rows = []

    total_customers = 0
    missed_boarding = 0

    busy_checkin = 0.0
    busy_security = 0.0
    busy_checkout = 0.0

    checkin_slots = [0.0] * max(checkin_counters, 1)
    security_slots = [0.0] * max(security_servers, 1)
    checkout_slots = [0.0] * max(checkout_desks, 1)

    t = 0.0
    while t < simulation_time_minutes and total_customers < number_of_passengers:
        t += interarrival_minutes(arrival_rate_per_hour)
        if t >= simulation_time_minutes:
            break

        total_customers += 1
        t_arrive = t
        arrival_times.append(t_arrive)

        total_wait = 0.0
        now = t_arrive

        if random.random() < p_needs_checkin:
            idx, available = next_available(checkin_slots)
            start = max(now, available)
            total_wait += start - now
            st = tri(checkin_min, checkin_mode, checkin_max)
            busy_checkin += st
            now = start + st
            checkin_slots[idx] = now

        if now < boarding_opens:
            now = boarding_opens

        if now > boarding_closes:
            missed_boarding += 1
            t_depart = now
            departure_times.append(t_depart)
            wait_times.append(total_wait)
            system_times.append(t_depart - t_arrive)
            processed_rows.append((total_customers, t_arrive, t_depart, total_wait, "Missed boarding"))
            continue

        idx, available = next_available(security_slots)
        start = max(now, available)
        total_wait += start - now
        now = start

        if now > boarding_closes:
            missed_boarding += 1
            t_depart = now
            departure_times.append(t_depart)
            wait_times.append(total_wait)
            system_times.append(t_depart - t_arrive)
            processed_rows.append((total_customers, t_arrive, t_depart, total_wait, "Missed at security"))
            continue

        st = tri(security_min, security_mode, security_max)
        busy_security += st
        now += st
        security_slots[idx] = now

        idx, available = next_available(checkout_slots)
        start = max(now, available)
        total_wait += start - now
        st = tri(checkout_min, checkout_mode, checkout_max)
        busy_checkout += st
        now = start + st
        checkout_slots[idx] = now

        t_depart = now
        departure_times.append(t_depart)
        wait_times.append(total_wait)
        system_times.append(t_depart - t_arrive)
        processed_rows.append((total_customers, t_arrive, t_depart, total_wait, "Completed"))

    horizon_candidates = [simulation_time_minutes, boarding_closes + 60]
    if departure_times:
        horizon_candidates.append(max(departure_times))
    horizon = max(horizon_candidates)

    def avg(values):
        return sum(values) / len(values) if values else 0.0

    util_checkin = busy_checkin / (checkin_counters * horizon) if checkin_counters > 0 else 0.0
    util_security = busy_security / (security_servers * horizon) if security_servers > 0 else 0.0
    util_checkout = busy_checkout / (checkout_desks * horizon) if checkout_desks > 0 else 0.0

    return {
        "total_customers": total_customers,
        "completed_customers": total_customers - missed_boarding,
        "missed_boarding": missed_boarding,
        "average_waiting_time_min": avg(wait_times),
        "average_system_time_min": avg(system_times),
        "average_arrival_time_min": avg(arrival_times),
        "average_departure_time_min": avg(departure_times),
        "util_checkin": util_checkin,
        "util_security": util_security,
        "util_checkout": util_checkout,
        "rows": processed_rows,
    }


class DarkSimulationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Airport Mission Control")

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        win_w = max(1100, int(screen_w * 0.88))
        win_h = max(700, int(screen_h * 0.84))
        pos_x = max(20, (screen_w - win_w) // 2)
        pos_y = max(20, (screen_h - win_h) // 2)
        self.root.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.root.minsize(1080, 680)
        self.root.configure(bg="#07101d")

        self.colors = {
            "page": "#07101d",
            "hero": "#0e1a2b",
            "dock": "#0f1724",
            "card": "#162233",
            "card_alt": "#1d2b3f",
            "text": "#e5eefb",
            "muted": "#91a4bc",
            "accent": "#4cc9f0",
            "accent_2": "#4895ef",
            "border": "#2a3a52",
            "success": "#2dd4bf",
            "warn": "#fbbf24",
            "danger": "#fb7185",
        }

        self.vars = {
            "seed": tk.StringVar(value="7"),
            "arrival_time": tk.StringVar(value="1.0"),
            "checkin_rate": tk.StringVar(value="5.0"),
            "security_rate": tk.StringVar(value="1.0"),
            "simulation_time": tk.StringVar(value="360"),
            "checkin_servers": tk.StringVar(value="5"),
            "security_servers": tk.StringVar(value="2"),
            "number_of_passengers": tk.StringVar(value="300"),
            "checkout_desks": tk.StringVar(value="2"),
            "checkout_min": tk.StringVar(value="0.5"),
            "checkout_mode": tk.StringVar(value="1.0"),
            "checkout_max": tk.StringVar(value="2.5"),
            "boarding_opens": tk.StringVar(value="370"),
            "boarding_closes": tk.StringVar(value="410"),
            "p_needs_checkin": tk.DoubleVar(value=0.70),
        }

        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.configure_styles()
        self.build_layout()

    def configure_styles(self):
        c = self.colors
        self.style.configure("Card.TFrame", background=c["card"])
        self.style.configure("AltCard.TFrame", background=c["card_alt"])
        self.style.configure("HeroTitle.TLabel", background=c["hero"], foreground=c["text"], font=("Segoe UI", 24, "bold"))
        self.style.configure("HeroBody.TLabel", background=c["hero"], foreground=c["muted"], font=("Segoe UI", 10))
        self.style.configure("Section.TLabel", background=c["card"], foreground=c["text"], font=("Segoe UI", 13, "bold"))
        self.style.configure("DockTitle.TLabel", background=c["dock"], foreground=c["text"], font=("Segoe UI", 18, "bold"))
        self.style.configure("Body.TLabel", background=c["dock"], foreground=c["muted"], font=("Segoe UI", 10))
        self.style.configure("Field.TLabel", background=c["dock"], foreground=c["muted"], font=("Segoe UI", 10))
        self.style.configure("MetricLabel.TLabel", background=c["card"], foreground=c["muted"], font=("Segoe UI", 10))
        self.style.configure("MetricValue.TLabel", background=c["card"], foreground=c["text"], font=("Segoe UI", 20, "bold"))
        self.style.configure("TEntry", fieldbackground=c["card_alt"], foreground=c["text"], insertcolor=c["text"], bordercolor=c["border"], lightcolor=c["border"], darkcolor=c["border"], padding=7)
        self.style.map("TEntry", fieldbackground=[("active", c["card_alt"]), ("focus", c["card_alt"])])
        self.style.configure("Run.TButton", background=c["accent_2"], foreground="#001018", padding=10, font=("Segoe UI", 10, "bold"), borderwidth=0)
        self.style.map("Run.TButton", background=[("active", c["accent"]), ("pressed", c["accent"])])
        self.style.configure("Ghost.TButton", background=c["card_alt"], foreground=c["text"], padding=10, font=("Segoe UI", 10, "bold"), borderwidth=0)
        self.style.map("Ghost.TButton", background=[("active", c["border"]), ("pressed", c["border"])])
        self.style.configure("Treeview", background=c["card"], fieldbackground=c["card"], foreground=c["text"], rowheight=30, font=("Segoe UI", 10), bordercolor=c["border"], lightcolor=c["border"], darkcolor=c["border"])
        self.style.configure("Treeview.Heading", background=c["card_alt"], foreground=c["text"], font=("Segoe UI", 10, "bold"))
        self.style.map("Treeview", background=[("selected", c["accent_2"])], foreground=[("selected", "#001018")])
        self.style.configure("Horizontal.TScale", background=c["dock"], troughcolor=c["card"], bordercolor=c["border"], lightcolor=c["border"], darkcolor=c["border"])

    def build_layout(self):
        shell = tk.Frame(self.root, bg=self.colors["page"])
        shell.pack(fill="both", expand=True, padx=16, pady=16)
        shell.grid_columnconfigure(0, weight=1)
        shell.grid_columnconfigure(1, weight=0)
        shell.grid_rowconfigure(1, weight=1)

        self.build_hero(shell)
        self.build_workspace(shell)
        self.update_probability_label()
        self.on_run()

    def build_hero(self, parent):
        hero = tk.Frame(parent, bg=self.colors["hero"], highlightthickness=1, highlightbackground=self.colors["border"])
        hero.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))
        hero.grid_columnconfigure(0, weight=1)
        hero.grid_columnconfigure(1, weight=0)

        left = tk.Frame(hero, bg=self.colors["hero"])
        left.grid(row=0, column=0, sticky="w", padx=20, pady=18)
        ttk.Label(left, text="Airport Mission Control", style="HeroTitle.TLabel").pack(anchor="w")
        ttk.Label(left, text="This layout uses a top banner, center analytics area, and a separate right-side control dock so it does not mirror your original UI.", style="HeroBody.TLabel").pack(anchor="w", pady=(4, 0))

        right = tk.Frame(hero, bg=self.colors["hero"])
        right.grid(row=0, column=1, sticky="e", padx=20)
        self.hero_stats = {
            "done": tk.StringVar(value="0 done"),
            "missed": tk.StringVar(value="0 missed"),
            "util": tk.StringVar(value="0.0% busiest"),
        }
        for i, key in enumerate(["done", "missed", "util"]):
            box = tk.Frame(right, bg=self.colors["card_alt"], highlightthickness=1, highlightbackground=self.colors["border"])
            box.grid(row=0, column=i, padx=(0 if i == 0 else 10, 0))
            tk.Label(box, textvariable=self.hero_stats[key], bg=self.colors["card_alt"], fg=self.colors["text"], font=("Segoe UI", 11, "bold"), padx=14, pady=12).pack()

    def build_workspace(self, parent):
        main = tk.Frame(parent, bg=self.colors["page"])
        main.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)

        dock = tk.Frame(parent, bg=self.colors["dock"], width=330, highlightthickness=1, highlightbackground=self.colors["border"])
        dock.grid(row=1, column=1, sticky="nsew")
        dock.grid_propagate(False)
        dock.grid_columnconfigure(0, weight=1)

        self.build_metrics(main)
        self.build_center(main)
        self.build_dock(dock)

    def build_metrics(self, parent):
        row = tk.Frame(parent, bg=self.colors["page"])
        row.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        for i in range(4):
            row.grid_columnconfigure(i, weight=1)

        self.metric_vars = {
            "total": tk.StringVar(value="0"),
            "wait": tk.StringVar(value="0.00 min"),
            "system": tk.StringVar(value="0.00 min"),
            "missed": tk.StringVar(value="0"),
        }
        items = [
            ("Total Customers", self.metric_vars["total"]),
            ("Average Wait", self.metric_vars["wait"]),
            ("Average System", self.metric_vars["system"]),
            ("Missed Boarding", self.metric_vars["missed"]),
        ]
        for i, (title, var) in enumerate(items):
            card = ttk.Frame(row, style="Card.TFrame", padding=18)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 12, 0))
            ttk.Label(card, text=title, style="MetricLabel.TLabel").pack(anchor="w")
            ttk.Label(card, textvariable=var, style="MetricValue.TLabel").pack(anchor="w", pady=(8, 0))

    def build_center(self, parent):
        body = tk.Frame(parent, bg=self.colors["page"])
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        top = tk.Frame(body, bg=self.colors["page"])
        top.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        top.grid_columnconfigure(0, weight=1)
        top.grid_columnconfigure(1, weight=1)

        summary = ttk.Frame(top, style="Card.TFrame", padding=18)
        summary.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ttk.Label(summary, text="Detailed matrices", style="Section.TLabel").pack(anchor="w")
        self.summary_text = tk.Text(summary, height=10, font=("Consolas", 10), bg=self.colors["card"], fg=self.colors["text"], bd=0, insertbackground=self.colors["text"], relief="flat")
        self.summary_text.pack(fill="both", expand=True, pady=(12, 0))

        util = ttk.Frame(top, style="AltCard.TFrame", padding=18)
        util.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        tk.Label(util, text="Resource Pressure", bg=self.colors["card_alt"], fg=self.colors["text"], font=("Segoe UI", 13, "bold")).pack(anchor="w")
        self.util_bars = {}
        self.util_labels = {}
        wrap = tk.Frame(util, bg=self.colors["card_alt"])
        wrap.pack(fill="both", expand=True, pady=(12, 0))
        for name in ["Check-in", "Security", "Checkout"]:
            block = tk.Frame(wrap, bg=self.colors["card_alt"])
            block.pack(fill="x", pady=7)
            row = tk.Frame(block, bg=self.colors["card_alt"])
            row.pack(fill="x")
            tk.Label(row, text=name, bg=self.colors["card_alt"], fg=self.colors["text"], font=("Segoe UI", 10, "bold")).pack(side="left")
            lbl = tk.Label(row, text="0.0%", bg=self.colors["card_alt"], fg=self.colors["muted"], font=("Segoe UI", 10))
            lbl.pack(side="right")
            canvas = tk.Canvas(block, height=18, bg=self.colors["card_alt"], highlightthickness=0)
            canvas.pack(fill="x", pady=(6, 0))
            self.util_bars[name] = canvas
            self.util_labels[name] = lbl

        self.build_table(body)

    def build_dock(self, dock):
        canvas = tk.Canvas(dock, bg=self.colors["dock"], highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(dock, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg=self.colors["dock"])

        scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas_window = canvas.create_window((0, 0), window=scroll_frame, anchor="nw")

        def resize_scroll_frame(event):
            canvas.itemconfigure(canvas_window, width=event.width)

        canvas.bind("<Configure>", resize_scroll_frame)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        dock.grid_rowconfigure(0, weight=1)
        dock.grid_columnconfigure(0, weight=1)

        ttk.Label(scroll_frame, text="Control Dock", style="DockTitle.TLabel").grid(
            row=0, column=0, sticky="w", padx=18, pady=(18, 4)
        )
        ttk.Label(
            scroll_frame,
            text="Compact controls on the side so the main area stays focused on results.",
            style="Body.TLabel",
        ).grid(row=1, column=0, sticky="w", padx=18, pady=(0, 12))

        fields = [
            ("Random Seed", "seed"),
            ("Arrival Time", "arrival_time"),
            ("Check-in Rate", "checkin_rate"),
            ("Security Rate", "security_rate"),
            ("Simulation Time", "simulation_time"),
            ("Check-in Servers", "checkin_servers"),
            ("Security Servers", "security_servers"),
            ("Passengers", "number_of_passengers"),
        ]
        row = 2
        for label, key in fields:
            ttk.Label(scroll_frame, text=label, style="Field.TLabel").grid(row=row, column=0, sticky="w", padx=18, pady=(8, 4))
            ttk.Entry(scroll_frame, textvariable=self.vars[key]).grid(row=row + 1, column=0, sticky="ew", padx=18)
            row += 2

        ttk.Label(scroll_frame, text="Needs Check-in Probability", style="Field.TLabel").grid(row=row, column=0, sticky="w", padx=18, pady=(10, 4))
        self.prob_label = ttk.Label(scroll_frame, text="70%", style="Field.TLabel")
        self.prob_label.grid(row=row, column=0, sticky="e", padx=18)
        row += 1
        ttk.Scale(scroll_frame, from_=0, to=1, variable=self.vars["p_needs_checkin"], command=self.update_probability_label).grid(row=row, column=0, sticky="ew", padx=18)
        row += 1

        buttons = tk.Frame(scroll_frame, bg=self.colors["dock"])
        buttons.grid(row=row, column=0, sticky="ew", padx=18, pady=(14, 18))
        buttons.grid_columnconfigure(0, weight=1)
        ttk.Button(buttons, text="Run Simulation", style="Run.TButton", command=self.on_run).grid(row=0, column=0, sticky="ew")
        ttk.Button(buttons, text="Randomize Inputs", style="Ghost.TButton", command=self.randomize_parameters).grid(row=1, column=0, sticky="ew", pady=(10, 0))

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def _bind_mousewheel(_event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)

        def _unbind_mousewheel(_event):
            canvas.unbind_all("<MouseWheel>")

        canvas.bind("<Enter>", _bind_mousewheel)
        canvas.bind("<Leave>", _unbind_mousewheel)

    def build_table(self, parent):
        table_card = ttk.Frame(parent, style="Card.TFrame", padding=18)
        table_card.grid(row=1, column=0, sticky="nsew")
        table_card.grid_columnconfigure(0, weight=1)
        table_card.grid_rowconfigure(1, weight=1)

        header = tk.Frame(table_card, bg=self.colors["card"])
        header.grid(row=0, column=0, sticky="ew")
        tk.Label(header, text="Passenger Timeline", bg=self.colors["card"], fg=self.colors["text"], font=("Segoe UI", 14, "bold")).pack(side="left")
        tk.Label(header, text="Full-width event monitor", bg=self.colors["card"], fg=self.colors["muted"], font=("Segoe UI", 10)).pack(side="right")

        columns = ("id", "arrival", "departure", "wait", "status")
        self.tree = ttk.Treeview(table_card, columns=columns, show="headings", height=18)
        self.tree.grid(row=1, column=0, sticky="nsew", pady=(14, 0))
        headings = {"id": "#", "arrival": "Arrival", "departure": "Departure", "wait": "Wait", "status": "Status"}
        widths = {"id": 60, "arrival": 120, "departure": 120, "wait": 100, "status": 220}
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor="center")

        scrollbar = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns", pady=(14, 0))
        self.tree.configure(yscrollcommand=scrollbar.set)

    def update_probability_label(self, *_):
        pct = int(round(self.vars["p_needs_checkin"].get() * 100))
        self.prob_label.configure(text=f"{pct}%")

    def collect_params(self):
        return {
            "seed": self.vars["seed"].get(),
            "arrival_time": self.vars["arrival_time"].get(),
            "checkin_rate": self.vars["checkin_rate"].get(),
            "security_rate": self.vars["security_rate"].get(),
            "simulation_time": self.vars["simulation_time"].get(),
            "checkin_servers": self.vars["checkin_servers"].get(),
            "security_servers": self.vars["security_servers"].get(),
            "number_of_passengers": self.vars["number_of_passengers"].get(),
            "checkout_desks": self.vars["checkout_desks"].get(),
            "checkout_min": self.vars["checkout_min"].get(),
            "checkout_mode": self.vars["checkout_mode"].get(),
            "checkout_max": self.vars["checkout_max"].get(),
            "boarding_opens": self.vars["boarding_opens"].get(),
            "boarding_closes": self.vars["boarding_closes"].get(),
            "p_needs_checkin": self.vars["p_needs_checkin"].get(),
        }

    def draw_util_bar(self, canvas, value, color):
        canvas.delete("all")
        width = max(canvas.winfo_width(), 280)
        canvas.create_rectangle(0, 2, width, 18, fill=self.colors["border"], outline="")
        fill_width = max(2, min(width, width * value))
        canvas.create_rectangle(0, 2, fill_width, 18, fill=color, outline="")

    def randomize_parameters(self):
        self.vars["seed"].set(str(random.randint(1, 9999)))
        self.vars["arrival_time"].set(f"{random.uniform(0.5, 3.0):.2f}")
        self.vars["checkin_rate"].set(f"{random.uniform(2.0, 8.0):.2f}")
        self.vars["security_rate"].set(f"{random.uniform(0.5, 3.0):.2f}")
        self.vars["simulation_time"].set(str(random.randint(180, 720)))
        self.vars["checkin_servers"].set(str(random.randint(1, 8)))
        self.vars["security_servers"].set(str(random.randint(1, 6)))
        self.vars["number_of_passengers"].set(str(random.randint(80, 500)))
        self.vars["checkout_desks"].set(str(random.randint(1, 4)))
        self.vars["boarding_opens"].set(str(random.randint(300, 420)))
        close_time = int(float(self.vars["boarding_opens"].get())) + random.randint(20, 80)
        self.vars["boarding_closes"].set(str(close_time))
        self.vars["p_needs_checkin"].set(round(random.uniform(0.35, 0.95), 2))
        self.update_probability_label()
        self.on_run()

    def on_run(self):
        try:
            results = run_simulation(self.collect_params())
        except Exception as e:
            messagebox.showerror("Invalid input", f"Please check your inputs.\n\n{e}")
            return

        self.metric_vars["total"].set(str(results["total_customers"]))
        self.metric_vars["wait"].set(f"{results['average_waiting_time_min']:.2f} min")
        self.metric_vars["system"].set(f"{results['average_system_time_min']:.2f} min")
        self.metric_vars["missed"].set(str(results["missed_boarding"]))

        busiest = max(results["util_checkin"], results["util_security"], results["util_checkout"]) * 100
        self.hero_stats["done"].set(f"{results['completed_customers']} done")
        self.hero_stats["missed"].set(f"{results['missed_boarding']} missed")
        self.hero_stats["util"].set(f"{busiest:.1f}% busiest")

        summary_lines = [
            f"Completed customers    : {results['completed_customers']}",
            f"Average arrival time   : {results['average_arrival_time_min']:.3f} min",
            f"Average departure time : {results['average_departure_time_min']:.3f} min",
            f"Check-in utilization   : {results['util_checkin']:.3f}",
            f"Security utilization   : {results['util_security']:.3f}",
            f"Checkout utilization   : {results['util_checkout']:.3f}",
        ]
        self.summary_text.delete("1.0", "end")
        self.summary_text.insert("1.0", "".join(summary_lines))

        util_map = {
            "Check-in": (results["util_checkin"], self.colors["accent"]),
            "Security": (results["util_security"], self.colors["success"]),
            "Checkout": (results["util_checkout"], self.colors["warn"]),
        }
        self.root.update_idletasks()
        for name, (value, color) in util_map.items():
            self.draw_util_bar(self.util_bars[name], value, color)
            self.util_labels[name].configure(text=f"{value * 100:.1f}%")

        for row in self.tree.get_children():
            self.tree.delete(row)
        for row in results["rows"][:150]:
            self.tree.insert("", "end", values=(row[0], f"{row[1]:.2f}", f"{row[2]:.2f}", f"{row[3]:.2f}", row[4]))


def main():
    root = tk.Tk()
    app = DarkSimulationApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
