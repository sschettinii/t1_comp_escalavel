import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

linhas = list(csv.DictReader(open("resultados/rf_modos.csv")))
for modo in ["seq", "tree", "split"]:
    pts = [(int(l["n"]), int(l["tempo_ms"]) / 1000) for l in linhas if l["modo"] == modo]
    plt.plot(*zip(*pts), marker="o", label=modo)
plt.xlabel("Tamanho do dataset (linhas)")
plt.ylabel("Tempo de treino (s)")
plt.title("Random Forest, 300 árvores (SGEMM)")
plt.legend()
plt.grid(alpha=0.3)
plt.savefig("resultados/rf_modos.png", dpi=150, bbox_inches="tight")
