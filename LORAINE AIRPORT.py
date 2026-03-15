import tkinter as tk
from tkinter import ttk, messagebox
import simpy
import random


class AirportSimulationUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Airport Check-in Simulation")
        self.root.geometry("1180x720")
        self.root.minsize(1080, 660)

        self.colors = {
            "page": "#f3f6fb",
            "sidebar": "#0f172a",
            "sidebar_text": "#e2e8f0",
            "card": "#ffffff",
            "text": "#0f172a",
            "muted": "#64748b",
            "line": "#dbe4ee",
            "accent": "#2563eb",
            "accent_dark": "#1d4ed8",
            "soft": "#eff6ff",
            "success": "#16a34a",
        }

        self.root.configure(bg=self.colors["page"])
        self.configure_styles()
        self.build_variables()
        self.build_layout()

    def configure_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("Card.TFrame", background=self.colors["card"])
        style.configure("Sidebar.TFrame", background=self.colors["sidebar"])
        style.configure(
            "Title.TLabel",
            background=self.colors["card"],
            foreground=self.colors["text"],
            font=("Segoe UI", 18, "bold"),
        )
        style.configure(
            "Body.TLabel",
            background=self.colors["card"],
            foreground=self.colors["muted"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "SidebarTitle.TLabel",
            background=self.colors["sidebar"],
            foreground="#ffffff",
            font=("Segoe UI", 18, "bold"),
        )
        style.configure(
            "SidebarText.TLabel",
            background=self.colors["sidebar"],
            foreground=self.colors["sidebar_text"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "FieldLabel.TLabel",
            background=self.colors["sidebar"],
            foreground=self.colors["sidebar_text"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "MetricTitle.TLabel",
            background=self.colors["card"],
            foreground=self.colors["muted"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "MetricValue.TLabel",
            background=self.colors["card"],
            foreground=self.colors["text"],
            font=("Segoe UI", 20, "bold"),
        )
        style.configure("TEntry", padding=7)
        style.configure(
            "Primary.TButton",
            background=self.colors["accent"],
            foreground="#ffffff",
            borderwidth=0,
            padding=10,
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "Primary.TButton",
            background=[("active", self.colors["accent_dark"]), ("pressed", self.colors["accent_dark"])],
            foreground=[("active", "#ffffff")],
        )
        style.configure(
            "Soft.TButton",
            background=self.colors["soft"],
            foreground=self.colors["accent_dark"],
            borderwidth=0,
            padding=10,
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "Soft.TButton",
            background=[("active", "#dbeafe"), ("pressed", "#dbeafe")],
            foreground=[("active", self.colors["accent_dark"])],
        )
        style.configure(
            "Treeview",
            background=self.colors["card"],
            fieldbackground=self.colors["card"],
            foreground=self.colors["text"],
            rowheight=30,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Treeview.Heading",
            background="#f8fafc",
            foreground=self.colors["text"],
            font=("Segoe UI", 10, "bold"),
        )

    def build_variables(self):
        self.entries = {
            "Random Seed": tk.StringVar(value="10"),
            "Arrival Time": tk.StringVar(value="3.0"),
            "Check-in Rate": tk.StringVar(value="5.0"),
            "Security Rate": tk.StringVar(value="2.0"),
            "Simulation Time": tk.StringVar(value="360"),
            "Check-in Servers": tk.StringVar(value="2"),
            "Security Servers": tk.StringVar(value="2"),
            "Number of Passengers": tk.StringVar(value="120"),
        }

        self.summary_vars = {
            "Number of Passengers": tk.StringVar(value="-"),
            "Average Time (minutes)": tk.StringVar(value="-"),
            "First Arrival Time": tk.StringVar(value="-"),
            "First Check-in Time": tk.StringVar(value="-"),
            "First Security In": tk.StringVar(value="-"),
            "First Security Out": tk.StringVar(value="-"),
            "First Departure Time": tk.StringVar(value="-"),
        }

        self.kpi_vars = {
            "Total Customers": tk.StringVar(value="-"),
            "Average Time": tk.StringVar(value="-"),
            "Counters": tk.StringVar(value="-"),
            "Seed": tk.StringVar(value="-"),
        }

    def build_layout(self):
        shell = tk.Frame(self.root, bg=self.colors["page"])
        shell.pack(fill="both", expand=True, padx=18, pady=18)
        shell.grid_columnconfigure(1, weight=1)
        shell.grid_rowconfigure(0, weight=1)

        self.build_sidebar(shell)
        self.build_main(shell)

    def build_sidebar(self, parent):
        sidebar = ttk.Frame(parent, style="Sidebar.TFrame", padding=18)
        sidebar.grid(row=0, column=0, sticky="ns", padx=(0, 18))
        sidebar.grid_columnconfigure(0, weight=1)

        ttk.Label(sidebar, text="Simulation Control", style="SidebarTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            sidebar,
            text="Different UI style with quick random testing and professional colors.",
            style="SidebarText.TLabel",
            wraplength=260,
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(6, 16))

        fields = [
            "Random Seed",
            "Arrival Time",
            "Check-in Rate",
            "Security Rate",
            "Simulation Time",
            "Check-in Servers",
            "Security Servers",
            "Number of Passengers",
        ]

        row = 2
        for field in fields:
            ttk.Label(sidebar, text=field, style="FieldLabel.TLabel").grid(row=row, column=0, sticky="w", pady=(8, 4))
            ttk.Entry(sidebar, textvariable=self.entries[field], width=26).grid(row=row + 1, column=0, sticky="ew")
            row += 2

        button_box = tk.Frame(sidebar, bg=self.colors["sidebar"])
        button_box.grid(row=row, column=0, sticky="ew", pady=(18, 0))
        button_box.grid_columnconfigure(0, weight=1)
        button_box.grid_columnconfigure(1, weight=1)

        ttk.Button(button_box, text="Randomize", style="Soft.TButton", command=self.randomize_parameters).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ttk.Button(button_box, text="Run Simulation", style="Primary.TButton", command=self.run_simulation).grid(
            row=0, column=1, sticky="ew", padx=(6, 0)
        )

        ttk.Button(sidebar, text="Clear Results", style="Soft.TButton", command=self.clear_results).grid(
            row=row + 1, column=0, sticky="ew", pady=(10, 0)
        )

    def build_main(self, parent):
        main = tk.Frame(parent, bg=self.colors["page"])
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(2, weight=1)

        self.build_kpi_row(main)
        self.build_summary_card(main)
        self.build_table_card(main)

    def build_kpi_row(self, parent):
        kpi_row = tk.Frame(parent, bg=self.colors["page"])
        kpi_row.grid(row=0, column=0, sticky="ew")
        for i in range(4):
            kpi_row.grid_columnconfigure(i, weight=1)

        items = [
            ("Total Customers", self.kpi_vars["Total Customers"]),
            ("Average Time", self.kpi_vars["Average Time"]),
            ("Counters", self.kpi_vars["Counters"]),
            ("Seed", self.kpi_vars["Seed"]),
        ]

        for i, (title, var) in enumerate(items):
            card = ttk.Frame(kpi_row, style="Card.TFrame", padding=18)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 12, 0))
            ttk.Label(card, text=title, style="MetricTitle.TLabel").pack(anchor="w")
            ttk.Label(card, textvariable=var, style="MetricValue.TLabel").pack(anchor="w", pady=(8, 0))

    def build_summary_card(self, parent):
        summary_card = ttk.Frame(parent, style="Card.TFrame", padding=18)
        summary_card.grid(row=1, column=0, sticky="ew", pady=(18, 18))
        summary_card.grid_columnconfigure(0, weight=1)
        summary_card.grid_columnconfigure(1, weight=1)

        left = tk.Frame(summary_card, bg=self.colors["card"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        right = tk.Frame(summary_card, bg=self.colors["card"])
        right.grid(row=0, column=1, sticky="nsew")

        ttk.Label(left, text="Run Summary", style="Title.TLabel").pack(anchor="w")
        ttk.Label(left, text="Key times from the first passenger and the overall run.", style="Body.TLabel").pack(anchor="w", pady=(4, 14))

        for label, var in self.summary_vars.items():
            row = tk.Frame(left, bg=self.colors["card"])
            row.pack(fill="x", pady=3)
            tk.Label(
                row,
                text=label,
                bg=self.colors["card"],
                fg=self.colors["muted"],
                font=("Segoe UI", 10),
                anchor="w",
            ).pack(side="left")
            tk.Label(
                row,
                textvariable=var,
                bg=self.colors["card"],
                fg=self.colors["text"],
                font=("Segoe UI", 10, "bold"),
                anchor="e",
            ).pack(side="right")

        ttk.Label(right, text="Simulation Notes", style="Title.TLabel").pack(anchor="w")
        notes = (
            "• This version keeps your original SimPy logic.\n"
            "• Randomize fills the inputs with valid values and runs immediately.\n"
            "• The layout is intentionally different: dark control sidebar + executive dashboard area."
        )
        tk.Label(
            right,
            text=notes,
            justify="left",
            wraplength=340,
            bg=self.colors["soft"],
            fg=self.colors["text"],
            font=("Segoe UI", 10),
            padx=14,
            pady=14,
        ).pack(fill="both", expand=True, pady=(10, 0))

    def build_table_card(self, parent):
        table_card = ttk.Frame(parent, style="Card.TFrame", padding=18)
        table_card.grid(row=2, column=0, sticky="nsew")
        table_card.grid_rowconfigure(1, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        ttk.Label(table_card, text="Passenger Results", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(table_card, text="Detailed event timings for each passenger.", style="Body.TLabel").grid(row=0, column=1, sticky="e")

        columns = ("Passenger", "Arrival", "Check-in", "Check-out", "Departure", "System Time")
        self.tree = ttk.Treeview(table_card, columns=columns, show="headings", height=16)

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=140, anchor="center")

        self.tree.grid(row=1, column=0, sticky="nsew", pady=(14, 0))

        scrollbar_y = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview)
        scrollbar_y.grid(row=1, column=1, sticky="ns", pady=(14, 0))
        self.tree.configure(yscrollcommand=scrollbar_y.set)

    def clear_results(self):
        for var in self.summary_vars.values():
            var.set("-")
        for var in self.kpi_vars.values():
            var.set("-")
        for row in self.tree.get_children():
            self.tree.delete(row)

    def randomize_parameters(self):
        self.entries["Random Seed"].set(str(random.randint(1, 9999)))
        self.entries["Arrival Time"].set(f"{random.uniform(0.8, 5.0):.2f}")
        self.entries["Check-in Rate"].set(f"{random.uniform(1.5, 8.0):.2f}")
        self.entries["Security Rate"].set(f"{random.uniform(0.5, 4.0):.2f}")
        self.entries["Simulation Time"].set(str(random.randint(120, 720)))
        self.entries["Check-in Servers"].set(str(random.randint(1, 8)))
        self.entries["Security Servers"].set(str(random.randint(1, 6)))
        self.entries["Number of Passengers"].set(str(random.randint(20, 250)))
        self.run_simulation()

    def passenger(self, env, checkin_counter, security_counter, passenger_id, results, checkin_rate, security_rate):
        arrival_time = env.now

        with checkin_counter.request() as request:
            yield request
            checkin_time = env.now
            checkin_service = random.expovariate(1.0 / checkin_rate)
            yield env.timeout(checkin_service)

        with security_counter.request() as request:
            yield request
            security_in = env.now
            security_service = random.expovariate(1.0 / security_rate)
            yield env.timeout(security_service)
            security_out = env.now

        departure_time = env.now

        results.append({
            "Passenger": passenger_id,
            "Arrival": arrival_time,
            "Check-in": checkin_time,
            "Security In": security_in,
            "Security Out": security_out,
            "Departure": departure_time,
            "System Time": departure_time - arrival_time,
        })

    def generator(self, env, checkin_counter, security_counter, total, results, arrival_time, checkin_rate, security_rate, simulation_time):
        for i in range(1, total + 1):
            interarrival = random.expovariate(1.0 / arrival_time)
            yield env.timeout(interarrival)
            if env.now > simulation_time:
                break
            env.process(self.passenger(env, checkin_counter, security_counter, i, results, checkin_rate, security_rate))

    def run_simulation(self):
        try:
            random_seed = int(self.entries["Random Seed"].get())
            arrival_time = float(self.entries["Arrival Time"].get())
            checkin_rate = float(self.entries["Check-in Rate"].get())
            security_rate = float(self.entries["Security Rate"].get())
            simulation_time = float(self.entries["Simulation Time"].get())
            num_checkin_servers = int(self.entries["Check-in Servers"].get())
            num_security_servers = int(self.entries["Security Servers"].get())
            total_customers = int(self.entries["Number of Passengers"].get())

            if total_customers <= 0 or arrival_time <= 0 or checkin_rate <= 0 or security_rate <= 0 or simulation_time <= 0 or num_checkin_servers <= 0 or num_security_servers <= 0:
                raise ValueError("All numeric values must be greater than zero.")

        except ValueError as e:
            messagebox.showerror("Invalid Input", f"Please enter valid values.\n\n{e}")
            return

        random.seed(random_seed)

        env = simpy.Environment()
        checkin_counter = simpy.Resource(env, capacity=num_checkin_servers)
        security_counter = simpy.Resource(env, capacity=num_security_servers)
        results = []

        env.process(
            self.generator(
                env,
                checkin_counter,
                security_counter,
                total_customers,
                results,
                arrival_time,
                checkin_rate,
                security_rate,
                simulation_time,
            )
        )
        env.run()

        if not results:
            messagebox.showwarning("No Results", "No simulation results were generated.")
            return

        results.sort(key=lambda x: x["Passenger"])
        total_time = sum(r["System Time"] for r in results)
        avg_time = total_time / len(results)
        first = results[0]

        self.summary_vars["Number of Passengers"].set(str(len(results)))
        self.summary_vars["Average Time (minutes)"].set(f"{avg_time:.2f}")
        self.summary_vars["First Arrival Time"].set(f"{first['Arrival']:.2f}")
        self.summary_vars["First Check-in Time"].set(f"{first['Check-in']:.2f}")
        self.summary_vars["First Security In"].set(f"{first['Security In']:.2f}")
        self.summary_vars["First Security Out"].set(f"{first['Security Out']:.2f}")
        self.summary_vars["First Departure Time"].set(f"{first['Departure']:.2f}")

        self.kpi_vars["Total Customers"].set(str(len(results)))
        self.kpi_vars["Average Time"].set(f"{avg_time:.2f} min")
        self.kpi_vars["Counters"].set(f"{num_checkin_servers}/{num_security_servers}")
        self.kpi_vars["Seed"].set(str(random_seed))

        for row in self.tree.get_children():
            self.tree.delete(row)

        for r in results:
            self.tree.insert(
                "",
                "end",
                values=(
                    r["Passenger"],
                    f"{r['Arrival']:.2f}",
                    f"{r['Check-in']:.2f}",
                    f"{r['Security In']:.2f}",
                    f"{r['Security Out']:.2f}",
                    f"{r['Departure']:.2f}",
                    f"{r['System Time']:.2f}",
                ),
            )


def main():
    root = tk.Tk()
    app = AirportSimulationUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
