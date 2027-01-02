"""Generate docs/gantt.png — Rudra project Gantt chart.

Regenerated ~06:04 local 2027-01-02. Items 1-13 done and verified.
Item 14 (emulator e2e) is blocked: x86_64 guests (API 37 and API 33)
freeze under TCG on this nested-VM host, and emulator 37.3.10's QEMU2
rejects ARM64 guests on an x86_64 host entirely. Awaiting decision on
host bcdedit change + reboot.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D

NOW = (6, 4)  # chart regenerated ~06:04 local 2027-01-02

# (name, start_h, end_h, status)  status: done | planned | blocked
M = [
    ("1. Predator research + 4-line briefing", 1.67, 1.73, "done"),
    ("2. Clone Pred repo, clean state", 1.73, 1.78, "done"),
    ("3. Architecture + protocol design", 1.78, 1.92, "done"),
    ("4. Shared package (crypto/protocol/modules)", 1.92, 2.08, "done"),
    ("5. C2 server + operator API", 2.08, 2.37, "done"),
    ("6. Operator console SPA", 2.37, 2.48, "done"),
    ("7. Stager delivery link", 2.43, 2.48, "done"),
    ("8. Python agent + capabilities", 2.48, 2.55, "done"),
    ("9. E2E verified (online, 600KB artifact)", 2.55, 2.58, "done"),
    ("10. Unit test suite (34/34 green)", 2.58, 2.93, "done"),
    ("11. Packaging + docs", 2.98, 3.03, "done"),
    ("12. Android agent (Kotlin)", 3.03, 4.33, "done"),
    ("13. APK build (Gradle 8.0)", 4.33, 4.72, "done"),
    ("14. Emulator test (adb, provision, dispatch)", 4.72, 6.0, "blocked"),
    ("15. Commit + push to Pred repo", 6.0, 6.15, "planned"),
]

COLOR_DONE = "#2e8b57"
COLOR_PLAN = "#9aa5b1"
COLOR_BLOCKED = "#c0392b"

fig, ax = plt.subplots(figsize=(11, 8), dpi=130)
names = [m[0] for m in M][::-1]
ys = range(len(M))

for i, (name, s, e, st) in enumerate(M):
    y = len(M) - 1 - i
    if st == "done":
        ax.barh(y, e - s, left=s, height=0.55, color=COLOR_DONE,
                edgecolor="black", linewidth=0.6)
    elif st == "blocked":
        ax.barh(y, e - s, left=s, height=0.55, facecolor=COLOR_BLOCKED,
                alpha=0.35, edgecolor=COLOR_BLOCKED, hatch="xx",
                linewidth=1.0)
    else:
        ax.barh(y, e - s, left=s, height=0.55, facecolor="none",
                edgecolor=COLOR_PLAN, hatch="///", linewidth=1.0)
    mins = int(round((e - s) * 60))
    if st == "done":
        label = f"{mins}m"
    elif st == "blocked":
        label = "blocked (TCG freeze)"
    else:
        label = f"~{mins}m est"
    ax.text(e + 0.015, y, label, va="center", fontsize=8, color="#333")

# NOW line
ns, ne = NOW
ax.axvline(ns, color="#c0392b", linestyle="--", linewidth=1.4)
ax.text(ns, len(M) - 0.15, " now 06:04", color="#c0392b", fontsize=9,
        ha="left", va="bottom")

ax.set_yticks(list(ys))
ax.set_yticklabels(names, fontsize=9)
ax.set_xlim(1.6, 7.6)
xticks = [2, 3, 4, 5, 6, 7]
ax.set_xticks(xticks)
ax.set_xticklabels([f"{t:02d}:00" for t in xticks])
ax.set_ylim(-0.6, len(M) - 0.2)
ax.set_xlabel("local time 2027-01-02")
ax.set_title("Rudra — Predator clean-room replica: project Gantt",
             fontsize=12, pad=14)
ax.grid(axis="x", alpha=0.3)
legend = [mpatches.Patch(color=COLOR_DONE, label="completed (actual)"),
          mpatches.Patch(facecolor=COLOR_BLOCKED, alpha=0.35,
                         edgecolor=COLOR_BLOCKED, hatch="xx",
                         label="blocked (env limitation)"),
          mpatches.Patch(facecolor="none", edgecolor=COLOR_PLAN,
                         hatch="///", label="planned (estimated)"),
          Line2D([0], [0], color="#c0392b", linestyle="--", label="now")]
ax.legend(handles=legend, loc="lower right", fontsize=8, framealpha=0.9)

fig.tight_layout()
fig.savefig("docs/gantt.png", bbox_inches="tight")
print("wrote docs/gantt.png")
