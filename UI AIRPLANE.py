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
    gate_agents = int(params["security_servers"])
    checkout_desks = int(params["checkout_desks"])
    number_of_passengers = int(params["number_of_passengers"])

    arrival_rate_per_hour = 60.0 / arrival_time if arrival_time > 0 else 60.0

    checkin_min = max(0.1, checkin_rate * 0.5)
    checkin_mode = max(0.1, checkin_rate)
    checkin_max = max(0.1, checkin_rate * 1.5)

    boarding_min = max(0.1, security_rate * 0.5)
    boarding_mode = max(0.1, security_rate)
    boarding_max = max(0.1, security_rate * 1.5)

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
    busy_gate = 0.0
    busy_checkout = 0.0

    checkin_slots = [0.0] * max(checkin_counters, 1)
    gate_slots = [0.0] * max(gate_agents, 1)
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

        idx, available = next_available(gate_slots)
        start = max(now, available)
        total_wait += start - now
        now = start

        if now > boarding_closes:
            missed_boarding += 1
            t_depart = now
            departure_times.append(t_depart)
            wait_times.append(total_wait)
            system_times.append(t_depart - t_arrive)
            processed_rows.append((total_customers, t_arrive, t_depart, total_wait, "Missed at gate"))
            continue

        st = tri(boarding_min, boarding_mode, boarding_max)
        busy_gate += st
        now += st
        gate_slots[idx] = now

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
    util_gate = busy_gate / (gate_agents * horizon) if gate_agents > 0 else 0.0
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
        "util_gate": util_gate,
        "util_checkout": util_checkout,
        "rows": processed_rows,
    }


# -----------------------------
# UI
# -----------------------------
class SimulationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Airport Flow Simulation UI")
        self.root.geometry("1380x860")
        self.root.configure(bg="#e9eef5")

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
            "checkin_min": tk.StringVar(value="2.5"),
            "checkin_mode": tk.StringVar(value="5.0"),
            "checkin_max": tk.StringVar(value="10.0"),
            "boarding_min": tk.StringVar(value="0.4"),
            "boarding_mode": tk.StringVar(value="0.8"),
            "boarding_max": tk.StringVar(value="1.8"),
            "checkout_min": tk.StringVar(value="0.5"),
            "checkout_mode": tk.StringVar(value="1.0"),
            "checkout_max": tk.StringVar(value="2.5"),
            "boarding_opens": tk.StringVar(value="370"),
            "boarding_closes": tk.StringVar(value="410"),
            "p_needs_checkin": tk.DoubleVar(value=0.70),
        }

        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.colors = {
            "page": "#e9eef5",
            "card": "#ffffff",
            "text": "#0f172a",
            "muted": "#64748b",
            "accent": "#1d4ed8",
            "accent_dark": "#1e3a8a",
            "line": "#dbe4ee",
            "soft": "#eff6ff",
            "bar_bg": "#dbe7f3",
        }
        self.style.configure("Card.TFrame", background=self.colors["card"])
        self.style.configure("Header.TLabel", font=("Segoe UI", 18, "bold"), background=self.colors["card"], foreground=self.colors["text"])
        self.style.configure("Sub.TLabel", font=("Segoe UI", 10), background=self.colors["card"], foreground=self.colors["muted"])
        self.style.configure("MetricTitle.TLabel", font=("Segoe UI", 10), background=self.colors["card"], foreground=self.colors["muted"])
        self.style.configure("MetricValue.TLabel", font=("Segoe UI", 18, "bold"), background=self.colors["card"], foreground=self.colors["text"])
        self.style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=8, background=self.colors["accent"], foreground="#ffffff", borderwidth=0)
        self.style.map("Accent.TButton", background=[("active", self.colors["accent_dark"]), ("pressed", self.colors["accent_dark"])], foreground=[("active", "#ffffff")])
        self.style.configure("Secondary.TButton", font=("Segoe UI", 10, "bold"), padding=8, background=self.colors["soft"], foreground=self.colors["accent_dark"], borderwidth=0)
        self.style.map("Secondary.TButton", background=[("active", "#dbeafe"), ("pressed", "#dbeafe")], foreground=[("active", self.colors["accent_dark"])])
        self.style.configure("Treeview", rowheight=28, font=("Segoe UI", 10), background=self.colors["card"], fieldbackground=self.colors["card"], foreground=self.colors["text"])
        self.style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#f8fafc", foreground=self.colors["text"])
        self.style.configure("TEntry", padding=6)
        self.style.configure("Horizontal.TScale", background=self.colors["card"])

        self.build_layout()

    def build_layout(self):
        container = tk.Frame(self.root, bg=self.colors["page"])
        container.pack(fill="both", expand=True, padx=18, pady=18)
        container.grid_columnconfigure(0, weight=0)
        container.grid_columnconfigure(1, weight=1)
        container.grid_rowconfigure(0, weight=1)

        left = ttk.Frame(container, style="Card.TFrame", padding=18)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 16))

        right = tk.Frame(container, bg=self.colors["page"])
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(2, weight=1)

        ttk.Label(left, text="Airport Flow Simulator", style="Header.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(left, text="Edit parameters and run the simulation.", style="Sub.TLabel").grid(row=1, column=0, sticky="w", pady=(0, 14))

        row = 2
        fields = [
            ("Random seed", "seed"),
            ("Arrival time", "arrival_time"),
            ("Check-in rate", "checkin_rate"),
            ("Security rate", "security_rate"),
            ("Simulation time", "simulation_time"),
            ("Check-in servers", "checkin_servers"),
            ("Security servers", "security_servers"),
            ("Number of passengers", "number_of_passengers"),
        ]

        for label, key in fields:
            ttk.Label(left, text=label, style="Sub.TLabel").grid(row=row, column=0, sticky="w", pady=(6, 2))
            ttk.Entry(left, textvariable=self.vars[key], width=20).grid(row=row + 1, column=0, sticky="ew", pady=(0, 4))
            row += 2

        ttk.Label(left, text="Probability customer needs check-in", style="Sub.TLabel").grid(row=row, column=0, sticky="w", pady=(8, 2))
        self.prob_label = ttk.Label(left, text="70%", style="Sub.TLabel")
        self.prob_label.grid(row=row, column=1, sticky="e")
        row += 1

        scale = ttk.Scale(left, from_=0, to=1, variable=self.vars["p_needs_checkin"], command=self.update_probability_label)
        scale.grid(row=row, column=0, sticky="ew", pady=(0, 12))
        left.grid_columnconfigure(0, weight=1)

        row += 1
        button_row = ttk.Frame(left, style="Card.TFrame")
        button_row.grid(row=row, column=0, sticky="ew", pady=(8, 0))
        button_row.grid_columnconfigure(0, weight=1)
        button_row.grid_columnconfigure(1, weight=1)
        ttk.Button(button_row, text="Randomize parameters", style="Secondary.TButton", command=self.randomize_parameters).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(button_row, text="Run simulation", style="Accent.TButton", command=self.on_run).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        metrics_frame = tk.Frame(right, bg=self.colors["page"])
        metrics_frame.grid(row=0, column=0, sticky="ew")
        for i in range(4):
            metrics_frame.grid_columnconfigure(i, weight=1)

        self.metric_vars = {
            "total_customers": tk.StringVar(value="0"),
            "average_waiting_time_min": tk.StringVar(value="0.00 min"),
            "average_system_time_min": tk.StringVar(value="0.00 min"),
            "missed_boarding": tk.StringVar(value="0"),
        }

        self.create_metric_card(metrics_frame, 0, "Total customers", self.metric_vars["total_customers"])
        self.create_metric_card(metrics_frame, 1, "Avg waiting time", self.metric_vars["average_waiting_time_min"])
        self.create_metric_card(metrics_frame, 2, "Avg system time", self.metric_vars["average_system_time_min"])
        self.create_metric_card(metrics_frame, 3, "Missed boarding", self.metric_vars["missed_boarding"])

        summary_card = ttk.Frame(right, style="Card.TFrame", padding=18)
        summary_card.grid(row=1, column=0, sticky="ew", pady=(16, 16))
        summary_card.grid_columnconfigure(0, weight=1)
        summary_card.grid_columnconfigure(1, weight=1)

        ttk.Label(summary_card, text="Run summary", style="Header.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(summary_card, text="Resource utilization", style="Header.TLabel").grid(row=0, column=1, sticky="w")

        self.summary_text = tk.Text(summary_card, height=10, width=46, font=("Consolas", 10), bd=0, bg=self.colors["card"], fg=self.colors["text"], insertbackground=self.colors["text"], highlightthickness=1, highlightbackground=self.colors["line"], relief="flat")
        self.summary_text.grid(row=1, column=0, sticky="nsew", padx=(0, 12), pady=(10, 0))

        util_frame = tk.Frame(summary_card, bg=self.colors["card"])
        util_frame.grid(row=1, column=1, sticky="nsew", pady=(10, 0))
        util_frame.grid_columnconfigure(1, weight=1)

        self.util_bars = {}
        self.util_labels = {}
        for i, name in enumerate(["Check-in", "Gate", "Checkout"]):
            ttk.Label(util_frame, text=name, style="Sub.TLabel").grid(row=i * 2, column=0, sticky="w", pady=(4, 0))
            lbl = ttk.Label(util_frame, text="0.0%", style="Sub.TLabel")
            lbl.grid(row=i * 2, column=2, sticky="e", padx=(8, 0))
            canvas = tk.Canvas(util_frame, width=260, height=18, bg=self.colors["card"], highlightthickness=0)
            canvas.grid(row=i * 2 + 1, column=0, columnspan=3, sticky="ew", pady=(2, 8))
            self.util_bars[name] = canvas
            self.util_labels[name] = lbl

        table_card = ttk.Frame(right, style="Card.TFrame", padding=18)
        table_card.grid(row=2, column=0, sticky="nsew")
        table_card.grid_rowconfigure(1, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        ttk.Label(table_card, text="Sample customers", style="Header.TLabel").grid(row=0, column=0, sticky="w")

        columns = ("id", "arrival", "departure", "wait", "status")
        self.tree = ttk.Treeview(table_card, columns=columns, show="headings", height=18)
        self.tree.grid(row=1, column=0, sticky="nsew", pady=(10, 0))

        headings = {
            "id": "#",
            "arrival": "Arrival",
            "departure": "Departure",
            "wait": "Wait",
            "status": "Status",
        }
        widths = {"id": 60, "arrival": 120, "departure": 120, "wait": 100, "status": 180}

        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor="center")

        scrollbar = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns", pady=(10, 0))
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.update_probability_label()
        self.on_run()

    def create_metric_card(self, parent, column, title, variable):
        card = ttk.Frame(parent, style="Card.TFrame", padding=18)
        card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 10, 0))
        ttk.Label(card, text=title, style="MetricTitle.TLabel").pack(anchor="w")
        ttk.Label(card, textvariable=variable, style="MetricValue.TLabel").pack(anchor="w", pady=(8, 0))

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

    def draw_util_bar(self, canvas, value):
        canvas.delete("all")
        width = max(canvas.winfo_width(), 260)
        height = 18
        canvas.create_rectangle(0, 2, width, height, fill=self.colors["bar_bg"], outline="")
        fill_width = max(2, min(width, width * value))
        canvas.create_rectangle(0, 2, fill_width, height, fill=self.colors["accent"], outline="")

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
            params = self.collect_params()
            results = run_simulation(params)
        except Exception as e:
            messagebox.showerror("Invalid input", f"Please check your inputs.\n\n{e}")
            return

        self.metric_vars["total_customers"].set(str(results["total_customers"]))
        self.metric_vars["average_waiting_time_min"].set(f"{results['average_waiting_time_min']:.2f} min")
        self.metric_vars["average_system_time_min"].set(f"{results['average_system_time_min']:.2f} min")
        self.metric_vars["missed_boarding"].set(str(results["missed_boarding"]))

        summary_lines = [
            f"Completed customers      : {results['completed_customers']}",
            f"Average arrival time     : {results['average_arrival_time_min']:.3f} min",
            f"Average departure time   : {results['average_departure_time_min']:.3f} min",
            f"Check-in utilization     : {results['util_checkin']:.3f}",
            f"Gate utilization         : {results['util_gate']:.3f}",
            f"Checkout utilization     : {results['util_checkout']:.3f}",
        ]
        self.summary_text.delete("1.0", "end")
        self.summary_text.insert("1.0", "\n".join(summary_lines))

        util_map = {
            "Check-in": results["util_checkin"],
            "Gate": results["util_gate"],
            "Checkout": results["util_checkout"],
        }
        self.root.update_idletasks()
        for name, value in util_map.items():
            self.draw_util_bar(self.util_bars[name], value)
            self.util_labels[name].configure(text=f"{value * 100:.1f}%")

        for row in self.tree.get_children():
            self.tree.delete(row)

        for row in results["rows"][:150]:
            self.tree.insert(
                "",
                "end",
                values=(
                    row[0],
                    f"{row[1]:.2f}",
                    f"{row[2]:.2f}",
                    f"{row[3]:.2f}",
                    row[4],
                ),
            )


def main():
    root = tk.Tk()
    app = SimulationApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
