#!/usr/bin/env python3
"""Gera os gráficos de tempo, memória e speedup dos experimentos completos.

Lê:
  - resultados/exp_paralelizacao.csv
  - resultados/exp_threads.csv

Salva os gráficos em resultados/graficos/:
  - par_tempo_<alg>.png
  - par_memoria_<alg>.png
  - threads_tempo_<alg>_<dataset>.png
  - threads_speedup_<alg>_<dataset>.png
  - threads_memoria_<alg>_<dataset>.png

Uso:
    python3 scripts/graficos_experimentos.py
    python3 scripts/graficos_experimentos.py --ms
"""

from __future__ import annotations

import argparse
import csv
import os
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

RAIZ = Path(__file__).resolve().parent.parent

NOMES_ALGORITMOS = {
    "rf": "Random Forest",
    "knn": "kNN",
}
NOMES_DATASETS = {
    "road": "3D Road Network",
    "sgemm": "SGEMM GPU Kernel Performance",
}

CORES = ["#2a78d6", "#eb6834", "#1baf7a", "#8e5ea2", "#eda100", "#c45850"]
MARCADORES = ["o", "s", "^", "D", "v", "P"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gera os gráficos dos experimentos.")
    parser.add_argument(
        "--entrada-par",
        default="resultados/exp_paralelizacao.csv",
        help="CSV do experimento com vs sem paralelização",
    )
    parser.add_argument(
        "--entrada-threads",
        default="resultados/exp_threads.csv",
        help="CSV do experimento de variação de threads",
    )
    parser.add_argument(
        "--pasta-saida",
        default="resultados/graficos",
        help="diretório onde os PNGs serão salvos",
    )
    parser.add_argument(
        "--ms",
        action="store_true",
        help="exibe tempo em milissegundos (padrão: segundos)",
    )
    parser.add_argument(
        "--nucleos-asterisco",
        type=int,
        default=os.cpu_count() or 1,
        help="número de núcleos lógicos correspondente a '*' (padrão: os.cpu_count())",
    )
    return parser.parse_args()


def estilizar_eixo(ax: plt.Axes) -> None:
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color="#e2e1dc", linewidth=0.8)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color("#8a8980")


def formatar_n(v: float, _pos: int) -> str:
    if v >= 1000:
        return f"{v / 1000:.0f}k"
    return f"{v:.0f}"


def ordem_threads(k: str, nucleos_asterisco: int) -> int:
    return nucleos_asterisco if k == "*" else int(k)


def rotulo_thread(k: str, nucleos_asterisco: int) -> str:
    return f"* ({nucleos_asterisco})" if k == "*" else k


def gerar_graficos_paralelizacao(
    caminho_csv: Path,
    pasta_saida: Path,
    divisor: float,
    unidade: str,
) -> None:
    if not caminho_csv.exists():
        print(f"[aviso] arquivo não encontrado, pulando: {caminho_csv}")
        return

    # dados[familia][dataset][modo][n] = lista de (tempo_ms, memoria_mb)
    dados: dict = defaultdict(
        lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    )
    info_modo: dict[tuple[str, str, str], tuple[str, str]] = {}

    with caminho_csv.open(encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            familia = linha["familia"]
            modo = linha["modo"]
            ds = linha["dataset"]
            n = int(linha["n"])
            dados[familia][ds][modo][n].append(
                (float(linha["tempo_ms"]), float(linha["memoria_mb"]))
            )
            info_modo[(familia, ds, modo)] = (linha["algoritmo"], linha["threads"])

    for familia, por_dataset in sorted(dados.items()):
        datasets = sorted(por_dataset)
        if not datasets:
            continue

        for metrica, idx, ylabel, prefixo_arquivo in (
            ("Tempo de execução", 0, f"Tempo de execução ({unidade})", "par_tempo"),
            ("Pico de memória (RSS)", 1, "Pico de memória RSS (MB)", "par_memoria"),
        ):
            fig, axes = plt.subplots(
                1, len(datasets), figsize=(6.5 * len(datasets), 4.4), dpi=200
            )
            if len(datasets) == 1:
                axes = [axes]

            for ax, ds in zip(axes, datasets):
                por_modo = por_dataset[ds]
                alg_sem, k_sem = info_modo.get((familia, ds, "sem_paralelizacao"), ("", "1"))
                alg_com, k_com = info_modo.get((familia, ds, "com_paralelizacao"), ("", "*"))

                rotulo_sem = (
                    "Sem paralelização (knnsequencial)"
                    if alg_sem == "knnsequencial"
                    else f"Sem paralelização (local[{k_sem}])"
                )
                rotulo_com = f"Com paralelização (local[{k_com}])"

                for modo, cor, marcador, rotulo in (
                    ("sem_paralelizacao", CORES[1], "s", rotulo_sem),
                    ("com_paralelizacao", CORES[0], "o", rotulo_com),
                ):
                    if modo not in por_modo:
                        continue
                    medidas = por_modo[modo]
                    ns = sorted(medidas)
                    escala = divisor if idx == 0 else 1.0
                    medias = [
                        sum(x[idx] for x in medidas[n]) / len(medidas[n]) / escala
                        for n in ns
                    ]
                    minimos = [min(x[idx] for x in medidas[n]) / escala for n in ns]
                    maximos = [max(x[idx] for x in medidas[n]) / escala for n in ns]

                    ax.fill_between(ns, minimos, maximos, color=cor, alpha=0.15, linewidth=0)
                    ax.plot(
                        ns,
                        medias,
                        color=cor,
                        linewidth=2,
                        marker=marcador,
                        markersize=5,
                        label=rotulo,
                    )

                ax.set_title(NOMES_DATASETS.get(ds, ds), loc="left", fontsize=11)
                ax.set_xlabel("Número de instâncias (n)")
                ax.set_ylabel(ylabel)
                ax.xaxis.set_major_formatter(FuncFormatter(formatar_n))
                estilizar_eixo(ax)
                ax.legend(frameon=False, fontsize=9)

            nome_alg = NOMES_ALGORITMOS.get(familia, familia)
            fig.suptitle(f"{nome_alg} — {metrica}: com vs sem paralelização", fontsize=12)
            fig.tight_layout()

            destino = pasta_saida / f"{prefixo_arquivo}_{familia}.png"
            fig.savefig(destino)
            plt.close(fig)
            print(f"[ok] {destino}")


def gerar_graficos_threads(
    caminho_csv: Path,
    pasta_saida: Path,
    divisor: float,
    unidade: str,
    nucleos_asterisco: int,
) -> None:
    if not caminho_csv.exists():
        print(f"[aviso] arquivo não encontrado, pulando: {caminho_csv}")
        return

    # dados[alg][dataset][n][k] = lista de (tempo_ms, memoria_mb)
    dados: dict = defaultdict(
        lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    )

    with caminho_csv.open(encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            alg = linha["algoritmo"]
            ds = linha["dataset"]
            n = int(linha["n"])
            k = linha["threads"]
            dados[alg][ds][n][k].append(
                (float(linha["tempo_ms"]), float(linha["memoria_mb"]))
            )

    for alg, por_dataset in sorted(dados.items()):
        nome_alg = NOMES_ALGORITMOS.get(alg, alg)
        for ds, por_n in sorted(por_dataset.items()):
            nome_ds = NOMES_DATASETS.get(ds, ds)
            ns = sorted(por_n)
            ks = sorted(
                {k for por_k in por_n.values() for k in por_k},
                key=lambda x: ordem_threads(x, nucleos_asterisco),
            )
            if not ns or not ks:
                continue

            # 1) Tempo x n (uma curva por numero de threads)
            fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=200)
            for i, k in enumerate(ks):
                cor = CORES[i % len(CORES)]
                marcador = MARCADORES[i % len(MARCADORES)]
                ns_k = [n for n in ns if k in por_n[n]]
                medias = [
                    sum(x[0] for x in por_n[n][k]) / len(por_n[n][k]) / divisor
                    for n in ns_k
                ]
                minimos = [min(x[0] for x in por_n[n][k]) / divisor for n in ns_k]
                maximos = [max(x[0] for x in por_n[n][k]) / divisor for n in ns_k]

                ax.fill_between(ns_k, minimos, maximos, color=cor, alpha=0.12, linewidth=0)
                ax.plot(
                    ns_k,
                    medias,
                    color=cor,
                    linewidth=2,
                    marker=marcador,
                    markersize=5,
                    label=f"{rotulo_thread(k, nucleos_asterisco)} threads",
                )

            ax.set_title(f"{nome_alg} — {nome_ds} (Tempo por número de threads)", loc="left", fontsize=11)
            ax.set_xlabel("Número de instâncias (n)")
            ax.set_ylabel(f"Tempo de execução ({unidade})")
            ax.xaxis.set_major_formatter(FuncFormatter(formatar_n))
            estilizar_eixo(ax)
            ax.legend(frameon=False, fontsize=9)
            fig.tight_layout()
            destino = pasta_saida / f"threads_tempo_{alg}_{ds}.png"
            fig.savefig(destino)
            plt.close(fig)
            print(f"[ok] {destino}")

            # 2) Speedup x threads (uma curva por tamanho n)
            xs_threads = [ordem_threads(k, nucleos_asterisco) for k in ks]
            rotulos_x = [rotulo_thread(k, nucleos_asterisco) for k in ks]

            fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=200)
            ax.plot(
                xs_threads,
                xs_threads,
                linestyle="--",
                color="#7a7a7a",
                linewidth=1.4,
                label="Speedup ideal (S = k)",
            )

            for i, n in enumerate(ns):
                if "1" not in por_n[n]:
                    continue
                t1 = sum(x[0] for x in por_n[n]["1"]) / len(por_n[n]["1"])
                cor = CORES[i % len(CORES)]
                marcador = MARCADORES[i % len(MARCADORES)]
                xs_validos = []
                speedups = []
                for k in ks:
                    if k not in por_n[n]:
                        continue
                    tk = sum(x[0] for x in por_n[n][k]) / len(por_n[n][k])
                    xs_validos.append(ordem_threads(k, nucleos_asterisco))
                    speedups.append(t1 / tk if tk > 0 else 0.0)

                ax.plot(
                    xs_validos,
                    speedups,
                    color=cor,
                    linewidth=2,
                    marker=marcador,
                    markersize=5,
                    label=f"n = {n:,}".replace(",", "."),
                )

            ax.set_title(f"{nome_alg} — {nome_ds} (Speedup por número de threads)", loc="left", fontsize=11)
            ax.set_xlabel("Número de threads (k)")
            ax.set_ylabel("Speedup (T₁ / Tₖ)")
            ax.set_xticks(xs_threads)
            ax.set_xticklabels(rotulos_x)
            estilizar_eixo(ax)
            ax.legend(frameon=False, fontsize=9)
            fig.tight_layout()
            destino = pasta_saida / f"threads_speedup_{alg}_{ds}.png"
            fig.savefig(destino)
            plt.close(fig)
            print(f"[ok] {destino}")

            # 3) Memória x threads (uma curva por tamanho n)
            fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=200)
            for i, n in enumerate(ns):
                cor = CORES[i % len(CORES)]
                marcador = MARCADORES[i % len(MARCADORES)]
                xs_validos = []
                medias_mem = []
                min_mem = []
                max_mem = []
                for k in ks:
                    if k not in por_n[n]:
                        continue
                    mems = [x[1] for x in por_n[n][k]]
                    xs_validos.append(ordem_threads(k, nucleos_asterisco))
                    medias_mem.append(sum(mems) / len(mems))
                    min_mem.append(min(mems))
                    max_mem.append(max(mems))

                ax.fill_between(xs_validos, min_mem, max_mem, color=cor, alpha=0.12, linewidth=0)
                ax.plot(
                    xs_validos,
                    medias_mem,
                    color=cor,
                    linewidth=2,
                    marker=marcador,
                    markersize=5,
                    label=f"n = {n:,}".replace(",", "."),
                )

            ax.set_title(f"{nome_alg} — {nome_ds} (Memória de pico por número de threads)", loc="left", fontsize=11)
            ax.set_xlabel("Número de threads (k)")
            ax.set_ylabel("Pico de memória RSS (MB)")
            ax.set_xticks(xs_threads)
            ax.set_xticklabels(rotulos_x)
            estilizar_eixo(ax)
            ax.legend(frameon=False, fontsize=9)
            fig.tight_layout()
            destino = pasta_saida / f"threads_memoria_{alg}_{ds}.png"
            fig.savefig(destino)
            plt.close(fig)
            print(f"[ok] {destino}")


def main() -> int:
    args = parse_args()
    pasta_saida = RAIZ / args.pasta_saida
    pasta_saida.mkdir(parents=True, exist_ok=True)
    divisor, unidade = (1.0, "ms") if args.ms else (1000.0, "s")

    gerar_graficos_paralelizacao(RAIZ / args.entrada_par, pasta_saida, divisor, unidade)
    gerar_graficos_threads(
        RAIZ / args.entrada_threads,
        pasta_saida,
        divisor,
        unidade,
        args.nucleos_asterisco,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
