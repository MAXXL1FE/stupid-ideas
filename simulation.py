import math
import heapq
import random
import tkinter as tk
from tkinter import ttk, messagebox
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


# ============================================================
# NORSU Enrollment System Discrete Event Simulation
# ------------------------------------------------------------
# Animated Python simulation of a university enrollment flow.
# Stages:
#   1. Entrance / Arrival
#   2. Document Verification
#   3. Academic Advising
#   4. Assessment
#   5. Payment
#   6. Final Enrollment / Registrar
#
# Features
# - True discrete-event simulation
# - Interactive Tkinter UI for input variables
# - Animated student movement through enrollment stages
# - Live metrics and charts
# - Bottleneck visibility through queue lengths and utilization
# - Reproducible via random seed
#
# Run:
#   python norsu_enrollment_simulation.py
# ============================================================


STAGES = [
    "Registration",
    "Admission Test (NOAT)",
    "Announcement of NOAT Passers",
    "Program Interview",
    "Announcement of Interview Passers",
    "Enrollment",
    "Claiming of Student Load",
]

STAGE_SHORT = {
    "Registration": "Register",
    "Admission Test (NOAT)": "NOAT",
    "Announcement of NOAT Passers": "NOAT Passers",
    "Program Interview": "Interview",
    "Announcement of Interview Passers": "Interview Passers",
    "Enrollment": "Enroll",
    "Claiming of Student Load": "Student Load",
}

STUDENT_TYPES = ["New", "Continuing", "Transferee"]
TYPE_COLORS = {
    "New": "#2563eb",
    "Continuing": "#059669",
    "Transferee": "#7c3aed",
}

REALISTIC_DEFAULTS = {
    "arrival_mix": {"New": 0.55, "Continuing": 0.20, "Transferee": 0.25},
    "registration_issue_probability": {"New": 0.08, "Continuing": 0.03, "Transferee": 0.10},
    "noat_pass_probability": {"New": 0.82, "Continuing": 1.00, "Transferee": 0.76},
    "interview_pass_probability": {"New": 0.86, "Continuing": 1.00, "Transferee": 0.80},
    "enrollment_dropout_probability": {"New": 0.02, "Continuing": 0.01, "Transferee": 0.03},
}


@dataclass(order=True)
class Event:
    time: float
    priority: int
    event_type: str = field(compare=False)
    student_id: Optional[int] = field(default=None, compare=False)
    stage: Optional[str] = field(default=None, compare=False)
    server_id: Optional[int] = field(default=None, compare=False)


@dataclass
class Student:
    student_id: int
    arrival_time: float
    student_type: str = "Continuing"
    service_start_times: Dict[str, float] = field(default_factory=dict)
    service_end_times: Dict[str, float] = field(default_factory=dict)
    service_durations: Dict[str, float] = field(default_factory=dict)
    current_stage: str = "Entrance"
    finished: bool = False
    docs_issue: bool = False
    needs_payment: bool = True
    advised_rework_done: bool = False
    assessment_recheck_done: bool = False
    dropped_reason: Optional[str] = None

    @property
    def first_service_start(self) -> Optional[float]:
        if not self.service_start_times:
            return None
        return min(self.service_start_times.values())

    @property
    def completion_time(self) -> Optional[float]:
        if not self.finished:
            return None
        return self.service_end_times.get("Final Enrollment")

    @property
    def total_wait(self) -> float:
        total_service = sum(self.service_durations.values())
        completion = self.completion_time
        if completion is None:
            return 0.0
        return max(0.0, completion - self.arrival_time - total_service)

    @property
    def total_time_in_system(self) -> float:
        completion = self.completion_time
        if completion is None:
            return 0.0
        return completion - self.arrival_time


@dataclass
class Server:
    server_id: int
    stage: str
    busy: bool = False
    student_id: Optional[int] = None
    total_busy_time: float = 0.0
    served_count: int = 0


class EnrollmentDES:
    def __init__(
        self,
        mean_interarrival: float = 1.5,
        sim_time: float = 300.0,
        seed: int = 42,
        queue_capacity: int = 80,
        stage_capacities: Optional[Dict[str, int]] = None,
        stage_means: Optional[Dict[str, float]] = None,
    ):
        self.mean_interarrival = float(mean_interarrival)
        self.sim_time = float(sim_time)
        self.seed = int(seed)
        self.queue_capacity = int(queue_capacity)
        self.rng = random.Random(self.seed)

        self.stage_capacities = stage_capacities or {
            "Registration": 4,
            "Admission Test (NOAT)": 3,
            "Announcement of NOAT Passers": 2,
            "Program Interview": 3,
            "Announcement of Interview Passers": 2,
            "Enrollment": 4,
            "Claiming of Student Load": 2,
        }
        self.stage_means = stage_means or {
            "Registration": 4.0,
            "Admission Test (NOAT)": 12.0,
            "Announcement of NOAT Passers": 2.0,
            "Program Interview": 8.0,
            "Announcement of Interview Passers": 2.0,
            "Enrollment": 10.0,
            "Claiming of Student Load": 3.0,
        }
        self.realistic = REALISTIC_DEFAULTS

        self.reset()

    def reset(self):
        self.clock = 0.0
        self.event_queue: List[Event] = []
        self.next_priority = 0
        self.next_student_id = 1

        self.students: Dict[int, Student] = {}
        self.stage_queues: Dict[str, List[int]] = {stage: [] for stage in STAGES}
        self.servers: Dict[str, List[Server]] = {
            stage: [Server(i + 1, stage) for i in range(self.stage_capacities[stage])]
            for stage in STAGES
        }

        self.arrivals = 0
        self.completed = 0
        self.dropped = 0
        self.dropout_reasons: Dict[str, int] = {
            "Congestion": 0,
            "Registration Issue": 0,
            "NOAT Failed": 0,
            "Interview Failed": 0,
            "Enrollment Abandonment": 0,
        }

        self.area_queue_by_stage = {stage: 0.0 for stage in STAGES}
        self.area_busy_by_stage = {stage: 0.0 for stage in STAGES}
        self.last_event_time = 0.0

        self.history: List[Tuple[float, Dict[str, int], Dict[str, int], int]] = []
        self.logs: List[str] = ["NORSU enrollment simulation initialized"]
        self.active_visual_positions: Dict[int, str] = {}
        self.completed_students_visual: List[int] = []

        first_arrival = self.expovariate(self.mean_interarrival)
        self.schedule(first_arrival, "arrival")
        self.snapshot()

    def expovariate(self, mean: float) -> float:
        u = max(1e-12, 1.0 - self.rng.random())
        return -mean * math.log(u)

    def schedule(self, time: float, event_type: str, student_id=None, stage=None, server_id=None):
        self.next_priority += 1
        heapq.heappush(
            self.event_queue,
            Event(
                time=time,
                priority=self.next_priority,
                event_type=event_type,
                student_id=student_id,
                stage=stage,
                server_id=server_id,
            ),
        )

    def log(self, message: str):
        self.logs.insert(0, f"[t={self.clock:.2f}] {message}")
        self.logs = self.logs[:250]

    def update_time_weighted_metrics(self, new_time: float):
        dt = max(0.0, new_time - self.last_event_time)
        for stage in STAGES:
            self.area_queue_by_stage[stage] += len(self.stage_queues[stage]) * dt
            busy_count = sum(1 for s in self.servers[stage] if s.busy)
            self.area_busy_by_stage[stage] += busy_count * dt
        self.last_event_time = new_time

    def snapshot(self):
        q = {stage: len(self.stage_queues[stage]) for stage in STAGES}
        b = {stage: sum(1 for s in self.servers[stage] if s.busy) for stage in STAGES}
        self.history.append((self.clock, q, b, self.completed))
        if len(self.history) > 2000:
            self.history = self.history[-2000:]

    def find_idle_server(self, stage: str) -> Optional[Server]:
        for server in self.servers[stage]:
            if not server.busy:
                return server
        return None

    def triangular_time(self, mean: float, spread_low: float = 0.55, spread_high: float = 1.65) -> float:
        low = max(0.1, mean * spread_low)
        mode = max(0.1, mean * 0.92)
        high = max(mode + 0.1, mean * spread_high)
        return self.rng.triangular(low, high, mode)

    def choose_student_type(self) -> str:
        r = self.rng.random()
        cumulative = 0.0
        for s_type, prob in self.realistic["arrival_mix"].items():
            cumulative += prob
            if r <= cumulative:
                return s_type
        return "Continuing"

    def bernoulli(self, probability: float) -> bool:
        return self.rng.random() < max(0.0, min(1.0, probability))

    def service_time_for(self, stage: str, student: Student) -> float:
        base = max(0.05, self.stage_means[stage])
        type_factor = {"New": 1.12, "Continuing": 0.88, "Transferee": 1.20}[student.student_type]
        duration = self.triangular_time(base * type_factor)
        if stage == "Registration" and student.docs_issue:
            duration *= 1.35
        if stage == "Admission Test (NOAT)":
            duration *= 1.10
        if stage == "Program Interview" and student.student_type in ("New", "Transferee"):
            duration *= 1.10
        if stage == "Announcement of NOAT Passers":
            duration *= 0.60
        if stage == "Announcement of Interview Passers":
            duration *= 0.60
        if stage == "Claiming of Student Load":
            duration *= 0.75
        return duration

    def route_to_stage(self, student_id: int, stage: str):
        student = self.students[student_id]
        student.current_stage = stage

        if stage == "Claiming of Student Load" and student.dropped_reason is not None:
            return

        total_in_system_queue = sum(len(self.stage_queues[s]) for s in STAGES)
        if total_in_system_queue >= self.queue_capacity:
            self.dropped += 1
            self.dropout_reasons["Congestion"] += 1
            student.current_stage = "Dropped"
            student.dropped_reason = "Congestion"
            self.active_visual_positions[student_id] = "Dropped"
            self.log(f"Student {student_id} leaves due to system congestion")
            return

        idle = self.find_idle_server(stage)
        if idle is not None:
            self.start_service(student_id, stage, idle)
        else:
            self.stage_queues[stage].append(student_id)
            self.active_visual_positions[student_id] = f"Queue:{stage}"
            self.log(f"Student {student_id} joins {STAGE_SHORT[stage]} queue (len={len(self.stage_queues[stage])})")

    def start_service(self, student_id: int, stage: str, server: Server):
        student = self.students[student_id]
        duration = self.service_time_for(stage, student)
        server.busy = True
        server.student_id = student_id
        student.service_start_times[stage] = self.clock
        student.service_durations[stage] = duration
        student.current_stage = stage
        self.active_visual_positions[student_id] = f"Service:{stage}:{server.server_id}"
        self.schedule(self.clock + duration, "departure", student_id=student_id, stage=stage, server_id=server.server_id)
        self.log(f"Student {student_id} ({student.student_type}) starts {STAGE_SHORT[stage]} at window {server.server_id} for {duration:.2f} min")

    def complete_stage(self, student_id: int, stage: str, server_id: int):
        student = self.students[student_id]
        server = self.servers[stage][server_id - 1]
        duration = student.service_durations.get(stage, 0.0)
        student.service_end_times[stage] = self.clock
        server.total_busy_time += duration
        server.served_count += 1
        server.busy = False
        server.student_id = None
        self.log(f"Student {student_id} completes {STAGE_SHORT[stage]} at window {server_id}")

        if self.stage_queues[stage]:
            next_id = self.stage_queues[stage].pop(0)
            self.start_service(next_id, stage, server)

        if stage == "Registration" and student.docs_issue:
            self.dropped += 1
            self.dropout_reasons["Registration Issue"] += 1
            student.dropped_reason = "Registration Issue"
            student.current_stage = "Dropped"
            self.active_visual_positions[student_id] = "Dropped"
            self.log(f"Student {student_id} stops due to registration requirements issue")
            return

        if stage == "Admission Test (NOAT)" and (student.student_type != "Continuing"):
            if not self.bernoulli(self.realistic["noat_pass_probability"][student.student_type]):
                self.dropped += 1
                self.dropout_reasons["NOAT Failed"] += 1
                student.dropped_reason = "NOAT Failed"
                student.current_stage = "Dropped"
                self.active_visual_positions[student_id] = "Dropped"
                self.log(f"Student {student_id} did not pass NOAT")
                return

        if stage == "Program Interview" and (student.student_type != "Continuing"):
            if not self.bernoulli(self.realistic["interview_pass_probability"][student.student_type]):
                self.dropped += 1
                self.dropout_reasons["Interview Failed"] += 1
                student.dropped_reason = "Interview Failed"
                student.current_stage = "Dropped"
                self.active_visual_positions[student_id] = "Dropped"
                self.log(f"Student {student_id} did not pass program interview")
                return

        if stage == "Enrollment" and self.bernoulli(self.realistic["enrollment_dropout_probability"][student.student_type]):
            self.dropped += 1
            self.dropout_reasons["Enrollment Abandonment"] += 1
            student.dropped_reason = "Enrollment Abandonment"
            student.current_stage = "Dropped"
            self.active_visual_positions[student_id] = "Dropped"
            self.log(f"Student {student_id} leaves during enrollment")
            return

        stage_index = STAGES.index(stage)
        if stage_index == len(STAGES) - 1:
            student.finished = True
            student.current_stage = "Completed"
            self.completed += 1
            self.active_visual_positions.pop(student_id, None)
            self.completed_students_visual.append(student_id)
            self.completed_students_visual = self.completed_students_visual[-60:]
            self.log(f"Student {student_id} completed claiming of student load")
        else:
            next_stage = STAGES[stage_index + 1]
            self.route_to_stage(student_id, next_stage)

    def handle_arrival(self):
        self.arrivals += 1
        student_id = self.next_student_id
        self.next_student_id += 1
        s_type = self.choose_student_type()
        student = Student(
            student_id=student_id,
            arrival_time=self.clock,
            student_type=s_type,
            docs_issue=self.bernoulli(self.realistic["registration_issue_probability"][s_type]),
            needs_payment=True,
        )
        self.students[student_id] = student
        self.active_visual_positions[student_id] = "Entrance"
        self.log(f"Student {student_id} ({s_type}) enters the NORSU admissions and enrollment pipeline")
        self.route_to_stage(student_id, STAGES[0])

        next_arrival = self.clock + self.expovariate(self.mean_interarrival)
        if next_arrival <= self.sim_time:
            self.schedule(next_arrival, "arrival")

    def step(self) -> bool:
        if not self.event_queue:
            return False

        event = heapq.heappop(self.event_queue)
        if event.time > self.sim_time:
            self.update_time_weighted_metrics(self.sim_time)
            self.clock = self.sim_time
            self.snapshot()
            return False

        self.update_time_weighted_metrics(event.time)
        self.clock = event.time

        if event.event_type == "arrival":
            self.handle_arrival()
        elif event.event_type == "departure":
            self.complete_stage(event.student_id, event.stage, event.server_id)

        self.snapshot()
        return True

    def metrics(self) -> Dict[str, float]:
        total_time = max(self.clock, 1e-9)
        finished = [s for s in self.students.values() if s.finished]
        avg_wait = sum(s.total_wait for s in finished) / len(finished) if finished else 0.0
        avg_system = sum(s.total_time_in_system for s in finished) / len(finished) if finished else 0.0
        avg_queue_total = sum(self.area_queue_by_stage.values()) / total_time
        throughput = self.completed / total_time
        overall_util_num = sum(self.area_busy_by_stage.values())
        overall_util_den = total_time * sum(max(1, self.stage_capacities[s]) for s in STAGES)
        utilization = overall_util_num / overall_util_den if overall_util_den else 0.0

        bottleneck_stage = max(STAGES, key=lambda s: len(self.stage_queues[s])) if STAGES else "-"
        max_queue_now = max((len(self.stage_queues[s]) for s in STAGES), default=0)
        completion_rate = self.completed / self.arrivals if self.arrivals else 0.0

        return {
            "clock": self.clock,
            "arrivals": self.arrivals,
            "completed": self.completed,
            "dropped": self.dropped,
            "avg_wait": avg_wait,
            "avg_system": avg_system,
            "avg_queue_total": avg_queue_total,
            "throughput": throughput,
            "utilization": utilization,
            "bottleneck_queue": max_queue_now,
            "bottleneck_stage": bottleneck_stage,
            "completion_rate": completion_rate,
        }

    def stage_avg_queue(self, stage: str) -> float:
        return self.area_queue_by_stage[stage] / max(self.clock, 1e-9)

    def stage_utilization(self, stage: str) -> float:
        denom = max(self.clock, 1e-9) * max(1, len(self.servers[stage]))
        return self.area_busy_by_stage[stage] / denom if denom else 0.0


class EnrollmentApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("NORSU Enrollment System Simulation")
        self.root.geometry("1560x930")
        self.root.configure(bg="#f8fafc")

        self.sim: Optional[EnrollmentDES] = None
        self.running = False
        self.after_id = None
        self.stage_windows: Dict[str, tk.Toplevel] = {}
        self.stage_window_canvases: Dict[str, tk.Canvas] = {}
        self.stage_window_stats: Dict[str, ttk.Label] = {}

        self.build_styles()
        self.build_ui()
        self.create_simulation()
        self.redraw_all()

    def build_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("Panel.TFrame", background="#f8fafc")
        style.configure("Header.TLabel", font=("Segoe UI", 24, "bold"), background="#f8fafc", foreground="#0f172a")
        style.configure("Sub.TLabel", font=("Segoe UI", 10), background="#f8fafc", foreground="#64748b")
        style.configure("CardTitle.TLabel", font=("Segoe UI", 11, "bold"), background="#ffffff", foreground="#0f172a")
        style.configure("Section.TLabel", font=("Segoe UI", 10, "bold"), background="#ffffff", foreground="#334155")
        style.configure("Metric.TLabel", font=("Segoe UI", 17, "bold"), background="#ffffff", foreground="#111827")
        style.configure("Toolbar.TButton", font=("Segoe UI", 10, "bold"), padding=(10, 8))
        style.configure("TButton", font=("Segoe UI", 10), padding=(8, 6))
        style.configure("TEntry", padding=6)
        style.configure("TLabel", background="#ffffff")

    def build_ui(self):
        outer = ttk.Frame(self.root, padding=12, style="Panel.TFrame")
        outer.pack(fill="both", expand=True)

        top = ttk.Frame(outer, style="Panel.TFrame")
        top.pack(fill="x", pady=(0, 10))
        ttk.Label(top, text="NORSU Enrollment Discrete Event Simulation", style="Header.TLabel").pack(anchor="w")
        ttk.Label(
            top,
            text="Admissions-to-enrollment dashboard covering registration, NOAT, interviews, enrollment, and student load claiming",
            style="Sub.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        body = ttk.Panedwindow(outer, orient=tk.HORIZONTAL)
        body.pack(fill="both", expand=True)

        left_shell = ttk.Frame(body, style="Card.TFrame", padding=0)
        right_shell = ttk.Frame(body, style="Panel.TFrame")
        body.add(left_shell, weight=1)
        body.add(right_shell, weight=4)

        left_shell.rowconfigure(0, weight=1)
        left_shell.columnconfigure(0, weight=1)

        self.left_canvas = tk.Canvas(left_shell, bg="#ffffff", highlightthickness=0, bd=0)
        self.left_canvas.grid(row=0, column=0, sticky="nsew")
        self.left_scroll = ttk.Scrollbar(left_shell, orient="vertical", command=self.left_canvas.yview)
        self.left_scroll.grid(row=0, column=1, sticky="ns")
        self.left_canvas.configure(yscrollcommand=self.left_scroll.set)

        self.left_panel = ttk.Frame(self.left_canvas, style="Card.TFrame", padding=14)
        self.left_window = self.left_canvas.create_window((0, 0), window=self.left_panel, anchor="nw")
        self.left_panel.bind("<Configure>", self._sync_left_scroll)
        self.left_canvas.bind("<Configure>", self._resize_left_panel)
        self.left_canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        self.right_panel = ttk.Frame(right_shell, style="Panel.TFrame")
        self.right_panel.pack(fill="both", expand=True)
        self.right_panel.columnconfigure(0, weight=1)
        self.right_panel.rowconfigure(1, weight=1)

        self.build_controls()
        self.build_metrics()
        self.build_visuals()

    def _sync_left_scroll(self, event=None):
        self.left_canvas.configure(scrollregion=self.left_canvas.bbox("all"))

    def _resize_left_panel(self, event):
        self.left_canvas.itemconfigure(self.left_window, width=event.width)

    def _on_mousewheel(self, event):
        try:
            self.left_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except Exception:
            pass

    def build_controls(self):
        header_card = ttk.Frame(self.left_panel, style="Card.TFrame", padding=0)
        header_card.pack(fill="x", pady=(0, 12))
        ttk.Label(header_card, text="Simulation Controls", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(header_card, text="Adjust capacity, timing, and animation settings. Scroll for more options.", style="Sub.TLabel").pack(anchor="w", pady=(2, 0))

        toolbar = ttk.Frame(self.left_panel, style="Card.TFrame")
        toolbar.pack(fill="x", pady=(0, 14))
        toolbar.columnconfigure((0, 1), weight=1)
        toolbar.columnconfigure((2, 3), weight=1)
        ttk.Button(toolbar, text="Create / Reset", style="Toolbar.TButton", command=self.create_simulation).grid(row=0, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(toolbar, text="Step Once", style="Toolbar.TButton", command=self.step_once).grid(row=0, column=1, sticky="ew", padx=3, pady=3)
        ttk.Button(toolbar, text="Run", style="Toolbar.TButton", command=self.run_sim).grid(row=1, column=0, sticky="ew", padx=3, pady=3)
        ttk.Button(toolbar, text="Pause", style="Toolbar.TButton", command=self.pause_sim).grid(row=1, column=1, sticky="ew", padx=3, pady=3)
        ttk.Button(toolbar, text="Run To End", style="Toolbar.TButton", command=self.run_to_end).grid(row=2, column=0, columnspan=2, sticky="ew", padx=3, pady=(3, 0))

        self.chart_window_minutes = 120.0

        self.vars = {
            "mean_interarrival": tk.DoubleVar(value=1.5),
            "sim_time": tk.DoubleVar(value=300.0),
            "seed": tk.IntVar(value=42),
            "queue_capacity": tk.IntVar(value=80),
            "doc_servers": tk.IntVar(value=3),
            "adv_servers": tk.IntVar(value=4),
            "assess_servers": tk.IntVar(value=2),
            "pay_servers": tk.IntVar(value=2),
            "final_servers": tk.IntVar(value=3),
            "doc_mean": tk.DoubleVar(value=3.0),
            "adv_mean": tk.DoubleVar(value=4.5),
            "assess_mean": tk.DoubleVar(value=3.5),
            "pay_mean": tk.DoubleVar(value=2.5),
            "final_mean": tk.DoubleVar(value=2.8),
            "steps_per_frame": tk.IntVar(value=1),
            "frame_delay": tk.IntVar(value=170),
            "chart_window": tk.DoubleVar(value=120.0),
        }

        sections = [
            (
                "Arrival and System",
                [
                    ("Mean student interarrival (min)", "mean_interarrival"),
                    ("Simulation horizon (min)", "sim_time"),
                    ("System queue capacity", "queue_capacity"),
                    ("Random seed", "seed"),
                ],
            ),
            (
                "Service Windows",
                [
                    ("Registration windows", "doc_servers"),
                    ("NOAT windows", "adv_servers"),
                    ("NOAT passers windows", "assess_servers"),
                    ("Interview windows", "pay_servers"),
                    ("Interview passers windows", "final_servers"),
                ],
            ),
            (
                "Stage Processing Time",
                [
                    ("Registration mean (min)", "doc_mean"),
                    ("NOAT mean (min)", "adv_mean"),
                    ("NOAT passers mean (min)", "assess_mean"),
                    ("Interview mean (min)", "pay_mean"),
                    ("Interview passers mean (min)", "final_mean"),
                ],
            ),
            (
                "Animation",
                [
                    ("Events per frame", "steps_per_frame"),
                    ("Animation delay ms", "frame_delay"),
                    ("Chart window minutes", "chart_window"),
                ],
            ),
        ]

        for section_title, fields in sections:
            card = ttk.Frame(self.left_panel, style="Card.TFrame", padding=12)
            card.pack(fill="x", pady=(0, 12))
            ttk.Label(card, text=section_title, style="Section.TLabel").pack(anchor="w", pady=(0, 6))
            for label, key in fields:
                row = ttk.Frame(card, style="Card.TFrame")
                row.pack(fill="x", pady=4)
                ttk.Label(row, text=label).pack(anchor="w")
                ttk.Entry(row, textvariable=self.vars[key]).pack(fill="x", pady=(3, 0))

        log_card = ttk.Frame(self.left_panel, style="Card.TFrame", padding=12)
        log_card.pack(fill="both", expand=True, pady=(0, 8))
        ttk.Label(log_card, text="Event Log", style="Section.TLabel").pack(anchor="w", pady=(0, 6))
        log_frame = ttk.Frame(log_card, style="Card.TFrame")
        log_frame.pack(fill="both", expand=True)
        self.log_box = tk.Text(
            log_frame,
            height=18,
            wrap="word",
            font=("Consolas", 9),
            relief="flat",
            bd=0,
            background="#f8fafc",
            foreground="#0f172a",
            padx=8,
            pady=8,
        )
        self.log_box.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_box.yview)
        sb.pack(side="right", fill="y")
        self.log_box.configure(yscrollcommand=sb.set)

    def open_stage_window(self, stage: str):
        existing = self.stage_windows.get(stage)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            existing.focus_force()
            self.draw_stage_window(stage)
            return

        win = tk.Toplevel(self.root)
        win.title(f"{stage} - Visual Detail")
        win.geometry("920x620")
        win.configure(bg="#f8fafc")
        win.transient(self.root)

        shell = ttk.Frame(win, padding=12, style="Panel.TFrame")
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(0, weight=1)
        shell.rowconfigure(1, weight=1)

        ttk.Label(shell, text=stage, style="Header.TLabel").grid(row=0, column=0, sticky="w")
        info = ttk.Label(shell, text="", style="Sub.TLabel")
        info.grid(row=0, column=0, sticky="e")

        canvas = tk.Canvas(shell, bg="#ffffff", highlightthickness=0)
        canvas.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        canvas.bind("<Configure>", lambda e, s=stage: self.draw_stage_window(s))

        self.stage_windows[stage] = win
        self.stage_window_canvases[stage] = canvas
        self.stage_window_stats[stage] = info
        win.protocol("WM_DELETE_WINDOW", lambda s=stage: self.close_stage_window(s))
        self.draw_stage_window(stage)

    def close_stage_window(self, stage: str):
        win = self.stage_windows.pop(stage, None)
        self.stage_window_canvases.pop(stage, None)
        self.stage_window_stats.pop(stage, None)
        if win is not None and win.winfo_exists():
            win.destroy()

    def draw_stage_window(self, stage: str):
        if self.sim is None:
            return
        canvas = self.stage_window_canvases.get(stage)
        if canvas is None or not canvas.winfo_exists():
            return

        c = canvas
        c.delete("all")
        w = max(700, c.winfo_width())
        h = max(420, c.winfo_height())
        c.create_rectangle(12, 12, w - 12, h - 12, fill="#ffffff", outline="")

        queue = self.sim.stage_queues[stage]
        servers = self.sim.servers[stage]
        busy = sum(1 for server in servers if server.busy)
        util = self.sim.stage_utilization(stage) * 100
        avg_q = self.sim.stage_avg_queue(stage)

        stats = self.stage_window_stats.get(stage)
        if stats is not None:
            stats.configure(text=f"Queue: {len(queue)}   |   Busy windows: {busy}/{len(servers)}   |   Utilization: {util:.1f}%   |   Avg queue: {avg_q:.2f}")

        c.create_text(28, 32, anchor="w", text="Stage overview", font=("Segoe UI", 12, "bold"), fill="#0f172a")
        c.create_text(28, 58, anchor="w", text=f"Current queue and service state for {stage}", font=("Segoe UI", 9), fill="#64748b")

        left_x1, left_y1, left_x2, left_y2 = 28, 88, w * 0.53, h - 36
        right_x1, right_y1, right_x2, right_y2 = w * 0.57, 88, w - 28, h - 36

        c.create_rectangle(left_x1, left_y1, left_x2, left_y2, fill="#f8fafc", outline="#e2e8f0", width=2)
        c.create_text(left_x1 + 14, left_y1 + 18, anchor="w", text="Live queue", font=("Segoe UI", 11, "bold"), fill="#334155")

        cols = max(3, int((left_x2 - left_x1 - 28) // 44))
        for idx, sid in enumerate(queue):
            row = idx // cols
            col = idx % cols
            ox = left_x1 + 18 + col * 42
            oy = left_y1 + 42 + row * 42
            if oy + 28 > left_y2 - 12:
                break
            student = self.sim.students.get(sid)
            fill = TYPE_COLORS.get(student.student_type, "#f59e0b") if student else "#fde68a"
            c.create_oval(ox, oy, ox + 28, oy + 28, fill=fill, outline="#ffffff", width=2)
            c.create_text(ox + 14, oy + 14, text=str(sid), font=("Segoe UI", 8, "bold"), fill="#ffffff")

        c.create_rectangle(right_x1, right_y1, right_x2, right_y2, fill="#f8fafc", outline="#e2e8f0", width=2)
        c.create_text(right_x1 + 14, right_y1 + 18, anchor="w", text="Service windows", font=("Segoe UI", 11, "bold"), fill="#334155")

        box_w = min(150, max(110, int((right_x2 - right_x1 - 42) / 2)))
        box_h = 82
        gap_x = 18
        gap_y = 18
        for idx, server in enumerate(servers):
            col = idx % 2
            row = idx // 2
            sx = right_x1 + 16 + col * (box_w + gap_x)
            sy = right_y1 + 42 + row * (box_h + gap_y)
            if sy + box_h > right_y2 - 10:
                break
            fill = "#dcfce7" if server.busy else "#eef2f7"
            outline = "#22c55e" if server.busy else "#cbd5e1"
            c.create_rectangle(sx, sy, sx + box_w, sy + box_h, fill=fill, outline=outline, width=2)
            c.create_text(sx + 12, sy + 16, anchor="w", text=f"Window {server.server_id}", font=("Segoe UI", 10, "bold"), fill="#0f172a")
            c.create_text(sx + 12, sy + 38, anchor="w", text=f"Served: {server.served_count}", font=("Segoe UI", 9), fill="#475569")
            if server.busy and server.student_id is not None:
                student = self.sim.students.get(server.student_id)
                label = f"Student {server.student_id}"
                if student is not None:
                    label += f" ({student.student_type})"
                c.create_text(sx + 12, sy + 60, anchor="w", text=label, font=("Segoe UI", 9), fill="#166534")
            else:
                c.create_text(sx + 12, sy + 60, anchor="w", text="Idle", font=("Segoe UI", 9), fill="#64748b")

        legend_y = h - 26
        c.create_text(28, legend_y, anchor="w", text="New", font=("Segoe UI", 9), fill=TYPE_COLORS["New"])
        c.create_text(90, legend_y, anchor="w", text="Continuing", font=("Segoe UI", 9), fill=TYPE_COLORS["Continuing"])
        c.create_text(190, legend_y, anchor="w", text="Transferee", font=("Segoe UI", 9), fill=TYPE_COLORS["Transferee"])

    def build_metrics(self):
        self.metrics_frame = ttk.Frame(self.right_panel)
        self.metrics_frame.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self.metric_labels = {}
        cards = [
            ("Clock", "clock"),
            ("Arrivals", "arrivals"),
            ("Completed", "completed"),
            ("Dropped", "dropped"),
            ("Avg Wait", "avg_wait"),
            ("Avg Time", "avg_system"),
            ("Utilization", "utilization"),
            ("Bottleneck", "bottleneck_stage"),
        ]

        for idx, (title, key) in enumerate(cards):
            self.metrics_frame.columnconfigure(idx, weight=1)
            card = ttk.Frame(self.metrics_frame, style="Card.TFrame", padding=10)
            card.grid(row=0, column=idx, sticky="nsew", padx=4)
            ttk.Label(card, text=title, style="CardTitle.TLabel").pack(anchor="w")
            lbl = ttk.Label(card, text="0", style="Metric.TLabel")
            lbl.pack(anchor="w", pady=(5, 0))
            self.metric_labels[key] = lbl

    def build_visuals(self):
        visual = ttk.Frame(self.right_panel)
        visual.grid(row=1, column=0, sticky="nsew")
        visual.columnconfigure(0, weight=3)
        visual.columnconfigure(1, weight=2)
        visual.rowconfigure(0, weight=1)
        visual.rowconfigure(1, weight=1)

        main_card = ttk.Frame(visual, style="Card.TFrame", padding=10)
        main_card.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 12))
        ttk.Label(main_card, text="Animated Enrollment Flow", style="CardTitle.TLabel").pack(anchor="w")
        self.main_canvas = tk.Canvas(main_card, bg="#f8fafc", highlightthickness=0, height=640)
        self.main_canvas.bind("<Configure>", lambda e: self.draw_flow_canvas())
        self.main_canvas.pack(fill="both", expand=True, pady=(8, 0))

        chart1_card = ttk.Frame(visual, style="Card.TFrame", padding=10)
        chart1_card.grid(row=0, column=1, sticky="nsew", pady=(0, 6))
        ttk.Label(chart1_card, text="Total Queue and Completed Over Time", style="CardTitle.TLabel").pack(anchor="w")
        self.chart_canvas = tk.Canvas(chart1_card, bg="#ffffff", highlightthickness=0, height=280)
        self.chart_canvas.bind("<Configure>", lambda e: self.draw_history_chart())
        self.chart_canvas.pack(fill="both", expand=True, pady=(8, 0))

        chart2_card = ttk.Frame(visual, style="Card.TFrame", padding=10)
        chart2_card.grid(row=1, column=1, sticky="nsew", pady=(6, 0))
        ttk.Label(chart2_card, text="Stage Queue / Utilization Snapshot", style="CardTitle.TLabel").pack(anchor="w")
        self.stage_canvas = tk.Canvas(chart2_card, bg="#ffffff", highlightthickness=0, height=280)
        self.stage_canvas.bind("<Configure>", lambda e: self.draw_stage_snapshot())
        self.stage_canvas.pack(fill="both", expand=True, pady=(8, 0))

    def create_simulation(self):
        try:
            self.pause_sim()
            stage_caps = {
                "Registration": max(1, self.vars["doc_servers"].get()),
                "Admission Test (NOAT)": max(1, self.vars["adv_servers"].get()),
                "Announcement of NOAT Passers": max(1, self.vars["assess_servers"].get()),
                "Program Interview": max(1, self.vars["pay_servers"].get()),
                "Announcement of Interview Passers": max(1, self.vars["final_servers"].get()),
                "Enrollment": max(1, self.vars["pay_servers"].get()),
                "Claiming of Student Load": max(1, self.vars["final_servers"].get()),
            }
            stage_means = {
                "Registration": max(0.05, float(self.vars["doc_mean"].get())),
                "Admission Test (NOAT)": max(0.05, float(self.vars["adv_mean"].get())),
                "Announcement of NOAT Passers": max(0.05, float(self.vars["assess_mean"].get())),
                "Program Interview": max(0.05, float(self.vars["pay_mean"].get())),
                "Announcement of Interview Passers": max(0.05, float(self.vars["final_mean"].get())),
                "Enrollment": max(0.05, float(self.vars["pay_mean"].get()) * 1.25),
                "Claiming of Student Load": max(0.05, float(self.vars["final_mean"].get()) * 0.9),
            }
            self.sim = EnrollmentDES(
                mean_interarrival=max(0.05, float(self.vars["mean_interarrival"].get())),
                sim_time=max(1.0, float(self.vars["sim_time"].get())),
                seed=int(self.vars["seed"].get()),
                queue_capacity=max(1, self.vars["queue_capacity"].get()),
                stage_capacities=stage_caps,
                stage_means=stage_means,
            )
            self.redraw_all()
        except Exception as exc:
            messagebox.showerror("Input error", f"Could not create simulation:{exc}")

    def run_sim(self):
        if self.sim is None or self.running:
            return
        self.running = True
        self.animate_loop()

    def pause_sim(self):
        self.running = False
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def step_once(self):
        if self.sim is None:
            return
        moved = self.sim.step()
        self.redraw_all()
        if not moved:
            self.pause_sim()

    def run_to_end(self):
        if self.sim is None:
            return
        self.pause_sim()
        guard = 0
        while self.sim.step():
            guard += 1
            if guard > 300000:
                break
        self.redraw_all()

    def animate_loop(self):
        if not self.running or self.sim is None:
            return
        steps = max(1, self.vars["steps_per_frame"].get())
        moved_any = False
        for _ in range(steps):
            if self.sim.step():
                moved_any = True
            else:
                self.running = False
                break
        self.redraw_all()
        if self.running and moved_any:
            delay = max(25, self.vars["frame_delay"].get())
            self.after_id = self.root.after(delay, self.animate_loop)
        else:
            self.running = False
            self.after_id = None

    def get_chart_window(self) -> float:
        try:
            return max(20.0, float(self.vars["chart_window"].get()))
        except Exception:
            return 120.0

    def redraw_all(self):
        self.update_metrics()
        self.update_logs()
        self.draw_flow_canvas()
        self.draw_history_chart()
        self.draw_stage_snapshot()
        for stage, win in list(self.stage_windows.items()):
            if win.winfo_exists():
                self.draw_stage_window(stage)
            else:
                self.close_stage_window(stage)

    def update_metrics(self):
        if self.sim is None:
            return
        m = self.sim.metrics()
        self.metric_labels["clock"].configure(text=f"{m['clock']:.1f} min")
        self.metric_labels["arrivals"].configure(text=str(m["arrivals"]))
        self.metric_labels["completed"].configure(text=str(m["completed"]))
        self.metric_labels["dropped"].configure(text=str(m["dropped"]))
        self.metric_labels["avg_wait"].configure(text=f"{m['avg_wait']:.2f}")
        self.metric_labels["avg_system"].configure(text=f"{m['avg_system']:.2f}")
        self.metric_labels["utilization"].configure(text=f"{m['utilization'] * 100:.1f}%")
        self.metric_labels["bottleneck_stage"].configure(text=STAGE_SHORT.get(m["bottleneck_stage"], m["bottleneck_stage"]))

    def update_logs(self):
        if self.sim is None:
            return
        self.log_box.delete("1.0", tk.END)
        self.log_box.insert(tk.END, "".join(self.sim.logs))

    def stage_positions(self, canvas_width: int) -> Dict[str, Tuple[int, int, int, int]]:
        usable_left = 110
        usable_right = max(usable_left + 860, canvas_width - 180)
        stage_width = max(150, min(190, int((usable_right - usable_left) / max(1, len(STAGES)) - 30)))
        gap = max(24, int((usable_right - usable_left - stage_width * len(STAGES)) / max(1, len(STAGES) - 1)))
        positions = {}
        for i, stage in enumerate(STAGES):
            x = usable_left + i * (stage_width + gap)
            positions[stage] = (x, 110, x + stage_width, 255)
        return positions

    def draw_flow_canvas(self):
        if self.sim is None:
            return
        c = self.main_canvas
        c.delete("all")
        w = max(980, c.winfo_width())
        h = max(650, c.winfo_height())
        c.create_rectangle(12, 12, w - 12, h - 12, fill="#ffffff", outline="")

        header_h = 54
        footer_h = 34
        completed_h = 82
        queue_h = 220
        stage_y1 = header_h + 42
        stage_y2 = stage_y1 + 145
        queue_y = stage_y2 + 86
        completed_y = h - completed_h - footer_h - 18

        c.create_text(36, 34, text="Enrollment Process Map", anchor="w", font=("Segoe UI", 13, "bold"), fill="#0f172a")
        c.create_text(36, 56, text="Responsive operational dashboard for NORSU student processing", anchor="w", font=("Segoe UI", 9), fill="#64748b")

        c.create_text(70, stage_y1 - 18, text="Entrance", font=("Segoe UI", 11, "bold"), fill="#334155")
        c.create_rectangle(34, stage_y1 + 6, 96, stage_y1 + 62, fill="#dbeafe", outline="#93c5fd", width=2)

        positions = self.stage_positions(w)
        for stage in STAGES:
            x1, _, x2, _ = positions[stage]
            positions[stage] = (x1, stage_y1, x2, stage_y2)

        prev_x = 96
        prev_y = stage_y1 + 32
        for stage in STAGES:
            x1, y1, x2, y2 = positions[stage]
            c.create_line(prev_x, prev_y, x1 - 18, (y1 + y2) / 2, arrow=tk.LAST, width=2, fill="#cbd5e1")
            prev_x = x2
            prev_y = (y1 + y2) / 2

        c.create_line(prev_x, prev_y, w - 120, prev_y, arrow=tk.LAST, width=2, fill="#cbd5e1")
        c.create_text(w - 88, prev_y - 26, text="Enrolled", font=("Segoe UI", 11, "bold"), fill="#166534")
        c.create_rectangle(w - 116, prev_y - 6, w - 58, prev_y + 44, fill="#dcfce7", outline="#22c55e", width=2)

        for stage in STAGES:
            x1, y1, x2, y2 = positions[stage]
            c.create_rectangle(x1, y1, x2, y2, fill="#f8fbff", outline="#c7d2fe", width=2)
            c.create_text(x1 + 14, y1 + 18, anchor="w", text=stage, font=("Segoe UI", 10, "bold"), fill="#1e3a8a")
            c.create_text(x1 + 14, y1 + 40, anchor="w", text=f"Queue {len(self.sim.stage_queues[stage])}", font=("Segoe UI", 9), fill="#334155")
            c.create_text(x1 + 14, y1 + 58, anchor="w", text=f"Windows {len(self.sim.servers[stage])}", font=("Segoe UI", 9), fill="#334155")
            btn_x1 = x2 - 98
            btn_y1 = y1 + 12
            btn_x2 = x2 - 14
            btn_y2 = y1 + 38
            c.create_rectangle(btn_x1, btn_y1, btn_x2, btn_y2, fill="#2563eb", outline="#1d4ed8", width=1, tags=(f"stage_btn_{STAGES.index(stage)}",))
            c.create_text((btn_x1 + btn_x2) / 2, (btn_y1 + btn_y2) / 2, text="Open", font=("Segoe UI", 9, "bold"), fill="#ffffff", tags=(f"stage_btn_{STAGES.index(stage)}",))
            c.tag_bind(f"stage_btn_{STAGES.index(stage)}", "<Button-1>", lambda e, s=stage: self.open_stage_window(s))

            server_cols = 2 if (x2 - x1) < 175 else 3
            server_box_w = min(42, max(30, int((x2 - x1 - 34) / max(2, server_cols))))
            server_gap = 10
            for idx, server in enumerate(self.sim.servers[stage][:6]):
                col = idx % server_cols
                row = idx // server_cols
                sx = x1 + 14 + col * (server_box_w + server_gap)
                sy = y1 + 82 + row * 34
                if sy + 22 > y2 - 10:
                    break
                fill = "#86efac" if server.busy else "#e2e8f0"
                outline = "#16a34a" if server.busy else "#94a3b8"
                c.create_rectangle(sx, sy, sx + server_box_w, sy + 22, fill=fill, outline=outline, width=2)
                label = str(server.student_id) if server.busy and server.student_id is not None else f"W{server.server_id}"
                c.create_text(sx + server_box_w / 2, sy + 11, text=label, font=("Segoe UI", 7, "bold"), fill="#0f172a")

        c.create_text(36, queue_y - 18, text="Live Queue Lanes", anchor="w", font=("Segoe UI", 12, "bold"), fill="#334155")
        lane_left = 28
        lane_right = w - 28
        lane_gap = 16
        lane_w = max(110, int((lane_right - lane_left - lane_gap * (len(STAGES) - 1)) / len(STAGES)))
        for i, stage in enumerate(STAGES):
            x = lane_left + i * (lane_w + lane_gap)
            c.create_text(x + lane_w / 2, queue_y, text=STAGE_SHORT[stage], font=("Segoe UI", 10, "bold"), fill="#334155")
            c.create_rectangle(x, queue_y + 12, x + lane_w, queue_y + queue_h - 12, fill="#f8fafc", outline="#cbd5e1", width=2)
            dot_size = 20
            cols = max(2, lane_w // 30)
            for j, sid in enumerate(self.sim.stage_queues[stage][:24]):
                row = j // cols
                col = j % cols
                ox = x + 10 + col * 26
                oy = queue_y + 28 + row * 26
                if oy + dot_size > queue_y + queue_h - 18:
                    break
                c.create_oval(ox, oy, ox + dot_size, oy + dot_size, fill="#fde68a", outline="#f59e0b")
                c.create_text(ox + dot_size / 2, oy + dot_size / 2, text=str(sid), font=("Segoe UI", 7, "bold"), fill="#7c2d12")

        c.create_text(36, completed_y - 10, text="Recently Enrolled Students", anchor="w", font=("Segoe UI", 11, "bold"), fill="#166534")
        c.create_rectangle(28, completed_y, w - 28, h - footer_h - 16, fill="#f0fdf4", outline="#bbf7d0")
        badge_x = 44
        badge_y = completed_y + 18
        for i, sid in enumerate(self.sim.completed_students_visual[-18:]):
            bx = badge_x + (i % 6) * max(120, int((w - 96) / 6))
            by = badge_y + (i // 6) * 22
            c.create_text(bx, by, text=f"Student {sid}", anchor="w", font=("Segoe UI", 9), fill="#166534")

        total_q = sum(len(self.sim.stage_queues[s]) for s in STAGES)
        c.create_rectangle(28, h - footer_h - 6, w - 28, h - 12, fill="#eef2ff", outline="")
        c.create_text(42, h - 23, anchor="w", text=(f"Clock: {self.sim.clock:.2f} min   |   Arrivals: {self.sim.arrivals}   |   Completed: {self.sim.completed}   |   Total queue: {total_q}   |   Dropped: {self.sim.dropped}"), font=("Segoe UI", 10, "bold"), fill="#3730a3")

    def draw_axes(self, canvas, x0, y0, x1, y1, title, ylabel):
        canvas.create_text(x0, y0 - 16, anchor="w", text=title, font=("Segoe UI", 10, "bold"), fill="#0f172a")
        canvas.create_line(x0, y1, x1, y1, fill="#94a3b8", width=2)
        canvas.create_line(x0, y0, x0, y1, fill="#94a3b8", width=2)
        canvas.create_text(x0 - 26, y0 + 10, text=ylabel, angle=90, font=("Segoe UI", 8), fill="#64748b")
        canvas.create_text(x1 - 10, y1 + 14, text="minutes", font=("Segoe UI", 8), fill="#64748b")

    def draw_history_chart(self):
        if self.sim is None:
            return
        c = self.chart_canvas
        c.delete("all")
        w = max(420, c.winfo_width())
        h = max(260, c.winfo_height())
        x0, y0, x1, y1 = 50, 28, w - 20, h - 34
        self.draw_axes(c, x0, y0, x1, y1, "Live Scrolling Queue and Completed Students", "count")

        hist = self.sim.history
        if len(hist) < 2:
            return

        window = self.get_chart_window()
        end_time = max(window, self.sim.clock)
        start_time = max(0.0, end_time - window)

        series_q = []
        series_completed = []
        max_y = 1
        for t, q, _, completed in hist:
            if t < start_time:
                continue
            total_q = sum(q.values())
            max_y = max(max_y, total_q, completed)
            series_q.append((t, total_q))
            series_completed.append((t, completed))

        if not series_q:
            return

        def px(t):
            return x0 + ((t - start_time) / max(1e-9, window)) * (x1 - x0)

        def py(v):
            return y1 - (v / max_y) * (y1 - y0)

        for i in range(5):
            gy = y1 - i * (y1 - y0) / 4
            gv = max_y * i / 4
            c.create_line(x0, gy, x1, gy, fill="#e2e8f0")
            c.create_text(x0 - 10, gy, text=f"{gv:.0f}", font=("Segoe UI", 8), fill="#64748b")

        for i in range(7):
            gx = x0 + i * (x1 - x0) / 6
            gt = start_time + i * window / 6
            c.create_line(gx, y0, gx, y1, fill="#f1f5f9")
            c.create_text(gx, y1 + 14, text=f"{gt:.0f}", font=("Segoe UI", 8), fill="#64748b")

        q_points = []
        comp_points = []
        for t, v in series_q:
            q_points.extend([px(t), py(v)])
        for t, v in series_completed:
            comp_points.extend([px(t), py(v)])

        if len(q_points) >= 4:
            c.create_line(*q_points, fill="#f59e0b", width=3, smooth=True)
        if len(comp_points) >= 4:
            c.create_line(*comp_points, fill="#10b981", width=3, smooth=True)

        c.create_rectangle(x1 - 165, y0 + 8, x1 - 10, y0 + 70, fill="#ffffff", outline="#e2e8f0")
        c.create_line(x1 - 150, y0 + 24, x1 - 120, y0 + 24, fill="#f59e0b", width=3)
        c.create_text(x1 - 112, y0 + 24, anchor="w", text="Total queue", font=("Segoe UI", 9))
        c.create_line(x1 - 150, y0 + 42, x1 - 120, y0 + 42, fill="#10b981", width=3)
        c.create_text(x1 - 112, y0 + 42, anchor="w", text="Completed", font=("Segoe UI", 9))
        c.create_text(x1 - 150, y0 + 60, anchor="w", text=f"Window: {window:.0f} min", font=("Segoe UI", 8), fill="#64748b")

    def draw_stage_snapshot(self):
        if self.sim is None:
            return
        c = self.stage_canvas
        c.delete("all")
        w = max(420, c.winfo_width())
        h = max(260, c.winfo_height())
        x0, y0, x1, y1 = 40, 26, w - 20, h - 36
        self.draw_axes(c, x0, y0, x1, y1, "Current Queue vs Stage Utilization", "scaled")

        n = len(STAGES)
        group_w = (x1 - x0) / max(1, n)
        max_q = max(1, max(len(self.sim.stage_queues[s]) for s in STAGES))

        for i, stage in enumerate(STAGES):
            cx = x0 + i * group_w + group_w / 2
            bw = min(24, group_w * 0.18)
            q_val = len(self.sim.stage_queues[stage])
            util = self.sim.stage_utilization(stage)
            q_h = (q_val / max_q) * (y1 - y0)
            util_h = util * (y1 - y0)
            c.create_rectangle(cx - 1.5 * bw, y1 - q_h, cx - 0.35 * bw, y1, fill="#f59e0b", outline="")
            c.create_rectangle(cx + 0.35 * bw, y1 - util_h, cx + 1.5 * bw, y1, fill="#3b82f6", outline="")
            c.create_text(cx, y1 + 14, text=STAGE_SHORT[stage], font=("Segoe UI", 8))
            c.create_text(cx, y0 - 2, text=f"{q_val}", font=("Segoe UI", 8), fill="#92400e")

        c.create_rectangle(x1 - 156, y0 + 8, x1 - 10, y0 + 54, fill="#ffffff", outline="#e2e8f0")
        c.create_rectangle(x1 - 142, y0 + 18, x1 - 122, y0 + 30, fill="#f59e0b", outline="")
        c.create_text(x1 - 114, y0 + 24, anchor="w", text="Queue", font=("Segoe UI", 9))
        c.create_rectangle(x1 - 142, y0 + 36, x1 - 122, y0 + 48, fill="#3b82f6", outline="")
        c.create_text(x1 - 114, y0 + 42, anchor="w", text="Utilization", font=("Segoe UI", 9))


def main():
    root = tk.Tk()
    app = EnrollmentApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
