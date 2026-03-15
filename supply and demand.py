import numpy as np
import matplotlib.pyplot as plt


def solve_equilibrium(a, b, c, d):
    """
    Solve equilibrium using matrix form:
        x + b y = a
       -d x + y = c
    """
    A = np.array([[1, b],
                  [-d, 1]], dtype=float)
    B = np.array([a, c], dtype=float)

    return np.linalg.solve(A, B)


# ============================================================
# FIGURE 1: ORIGINAL PARAMETERS
# ============================================================
a, b, c, d = 40, 0.3, 5, 0.2
x_eq1, y_eq1 = solve_equilibrium(a, b, c, d)

x1 = np.linspace(0, a, 300)
y1_line1 = (a - x1) / b
y1_line2 = c + d * x1

plt.figure(1)
plt.plot(x1, y1_line1, label="y = (a - x)/b")
plt.plot(x1, y1_line2, label="y = c + dx")
plt.scatter(x_eq1, y_eq1)
plt.text(x_eq1 + 1, y_eq1 + 1,
         f"({x_eq1:.2f}, {y_eq1:.2f})")

plt.xlabel("Number of Students (x)")
plt.ylabel("Noise Level (y)")
plt.title("Figure 1: Original Classroom Interaction Model")
plt.legend()
plt.grid(True)


# ============================================================
# FIGURE 2: WHAT-IF SCENARIO
# ============================================================
a2, b2 = 50, 0.5
x_eq2, y_eq2 = solve_equilibrium(a2, b2, c, d)

x2 = np.linspace(0, a2, 300)
y2_line1 = (a2 - x2) / b2
y2_line2 = c + d * x2

plt.figure(2)
plt.plot(x2, y2_line1, label="y = (a - x)/b")
plt.plot(x2, y2_line2, label="y = c + dx")
plt.scatter(x_eq2, y_eq2)
plt.text(x_eq2 + 1, y_eq2 + 1,
         f"({x_eq2:.2f}, {y_eq2:.2f})")

plt.xlabel("Number of Students (x)")
plt.ylabel("Noise Level (y)")
plt.title("Figure 2: What-If Scenario (a = 50, b = 0.5)")
plt.legend()
plt.grid(True)


# ============================================================
# SHOW BOTH FIGURES
# ============================================================
plt.show()