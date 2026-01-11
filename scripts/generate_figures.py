
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

out = Path(__file__).resolve().parents[1] / "figures"
out.mkdir(exist_ok=True)

# Architecture plot
fig, ax = plt.subplots(figsize=(8,5))
ax.set_title("Agent-Matrix Architecture")
ax.axis("off")
ax.text(0.5,0.5,"Registry → Guardian → AI → Architect → Sandbox",ha="center")
plt.savefig(out/"architecture.png", dpi=300)
plt.close()

# Entropy plot
t = np.linspace(0,48,200)
entropy_un = 0.2 + 0.03*t
entropy_gov = 0.4*(1-np.exp(-t/10))
plt.figure()
plt.plot(t, entropy_un, label="Unmanaged")
plt.plot(t, entropy_gov, label="Governed")
plt.legend()
plt.xlabel("Time (h)")
plt.ylabel("Entropy")
plt.title("Agent Entropy Over Time")
plt.savefig(out/"entropy.png", dpi=300)
plt.close()
