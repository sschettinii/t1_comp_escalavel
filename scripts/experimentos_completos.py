#!/usr/bin/env python3
"""Executa os experimentos de tempo e memória para Random Forest e kNN sem alterar arquivos .scala.

Dois blocos de experimentos, ambos crescendo até o conjunto inteiro de cada dataset:
  1. paralelizacao : com vs sem paralelização
       - kNN: knnsequencial (1 thread) vs knn (local[*])
       - RF : rf com 1 thread (local[1]) vs rf paralelo (local[*])
  2. threads       : variação do número de threads (1, 2, 4, 8, *) em diferentes tamanhos n

Como funciona sem alterar o código Scala:
  - Obtém o classpath compilado uma única vez via `sbt -batch "export Runtime / fullClasspath"`.
  - Executa cada rodada diretamente via `java -Xmx4g -cp <classpath> Main <alg> <dataset> <n> <k>`
    sob `/usr/bin/time` para medir o pico de memória (Max RSS em MB) isoladamente por execução.
  - Lê a linha padrão impressa por Main.scala:
      RESULTADO,<algoritmo>,<dataset>,<n>,<threads>,<tempo_ms>,<rmse>

Exemplos de uso:
    python3 scripts/experimentos_completos.py --sobrescrever
    python3 scripts/experimentos_completos.py --modo paralelizacao --sobrescrever
    python3 scripts/experimentos_completos.py --modo threads --retomar
    python3 scripts/experimentos_completos.py --algoritmos rf --datasets road --repeticoes 3
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PREFIXO = "RESULTADO,"

ARQUIVOS_DATASETS = {
    "road": RAIZ / "data" / "road_network_3d.csv",
    "sgemm": RAIZ / "data" / "sgemm_gpu.csv",
}

CABECALHO_PAR = (
    "familia",
    "modo",
    "algoritmo",
    "dataset",
    "n",
    "threads",
    "repeticao",
    "tempo_ms",
    "memoria_mb",
    "rmse",
    "data_hora",
)

CABECALHO_THREADS = (
    "algoritmo",
    "dataset",
    "n",
    "threads",
    "repeticao",
    "tempo_ms",
    "memoria_mb",
    "rmse",
    "data_hora",
)

CABECALHO_RESUMO_PAR = (
    "familia",
    "dataset",
    "n",
    "alg_sem_par",
    "threads_sem_par",
    "alg_com_par",
    "threads_com_par",
    "repeticoes_sem_par",
    "repeticoes_com_par",
    "tempo_sem_par_media_ms",
    "tempo_sem_par_min_ms",
    "tempo_sem_par_max_ms",
    "tempo_com_par_media_ms",
    "tempo_com_par_min_ms",
    "tempo_com_par_max_ms",
    "speedup",
    "memoria_sem_par_media_mb",
    "memoria_com_par_media_mb",
    "rmse_sem_par_medio",
    "rmse_com_par_medio",
)

CABECALHO_RESUMO_THREADS = (
    "algoritmo",
    "dataset",
    "n",
    "threads",
    "nucleos_efetivos",
    "repeticoes",
    "tempo_media_ms",
    "tempo_min_ms",
    "tempo_max_ms",
    "speedup",
    "eficiencia",
    "memoria_media_mb",
    "memoria_min_mb",
    "memoria_max_mb",
    "rmse_medio",
)

RE_RSS_DARWIN = re.compile(r"^\s*(\d+)\s+maximum resident set size\s*$", re.IGNORECASE)
RE_RSS_LINUX = re.compile(r"Maximum resident set size \(kbytes\):\s*(\d+)", re.IGNORECASE)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--modo",
        choices=("paralelizacao", "threads", "todos"),
        default="todos",
        help="qual bloco de experimentos executar (padrão: todos)",
    )
    parser.add_argument(
        "--algoritmos",
        nargs="+",
        choices=("rf", "knn"),
        default=["rf", "knn"],
        help="famílias de algoritmos (padrão: rf knn)",
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        choices=("road", "sgemm"),
        default=["road", "sgemm"],
        help="datasets a testar (padrão: road sgemm)",
    )
    parser.add_argument(
        "--fracoes-par",
        nargs="+",
        type=float,
        default=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
        help="frações do dataset usadas no experimento com vs sem paralelização",
    )
    parser.add_argument(
        "--fracoes-threads",
        nargs="+",
        type=float,
        default=[0.1, 0.25, 0.5, 0.75, 1.0],
        help="frações do dataset usadas no experimento de variação de threads",
    )
    parser.add_argument(
        "--tamanhos",
        nargs="+",
        type=int,
        default=None,
        help="sobrescreve as frações com uma lista explícita de valores de n",
    )
    parser.add_argument(
        "--threads-par",
        default="*",
        help="valor de k para a execução paralela no experimento com vs sem paralelização (padrão: *)",
    )
    parser.add_argument(
        "--threads",
        nargs="+",
        default=["1", "2", "4", "8", "*"],
        help="valores de k no experimento de variação de threads (padrão: 1 2 4 8 *)",
    )
    parser.add_argument(
        "--repeticoes",
        type=int,
        default=3,
        help="repetições por ponto (padrão: 3)",
    )
    parser.add_argument(
        "--classe",
        default="Main",
        help="classe principal Scala (padrão: Main)",
    )
    parser.add_argument(
        "--heap",
        default="4g",
        help="tamanho máximo de heap passado para java -Xmx (padrão: 4g)",
    )
    parser.add_argument(
        "--pasta-saida",
        default="resultados",
        help="diretório onde os CSVs serão salvos (padrão: resultados)",
    )
    parser.add_argument(
        "--sobrescrever",
        action="store_true",
        help="sobrescreve os CSVs existentes em vez de anexar",
    )
    parser.add_argument(
        "--retomar",
        action="store_true",
        help="pula execuções que já atingiram o número de repetições no CSV",
    )
    return parser.parse_args()


def localizar_ferramentas() -> tuple[str, str]:
    sbt = shutil.which("sbt")
    if sbt is None:
        sys.exit("[erro] sbt não encontrado no PATH.")
    java = shutil.which("java")
    if java is None:
        sys.exit("[erro] java não encontrado no PATH.")
    return sbt, java


def obter_classpath(sbt: str) -> str:
    print("[info] compilando projeto e exportando classpath via sbt...", flush=True)
    proc = subprocess.run(
        [sbt, "-batch", "export Runtime / fullClasspath"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        sys.exit(f"[erro] falha ao compilar/exportar classpath (código {proc.returncode}).")

    separador = os.pathsep
    candidatos = [
        linha.strip()
        for linha in proc.stdout.splitlines()
        if separador in linha and not linha.strip().startswith("[")
    ]
    if not candidatos:
        sys.exit("[erro] não foi possível extrair o classpath da saída do sbt.")
    return candidatos[-1]


def contar_instancias(dataset: str) -> int:
    caminho = ARQUIVOS_DATASETS[dataset]
    if not caminho.exists():
        sys.exit(f"[erro] dataset não encontrado: {caminho}. Rode download_data.py primeiro.")
    with caminho.open(encoding="utf-8") as arquivo:
        next(arquivo, None)
        return sum(1 for linha in arquivo if linha.strip())


def calcular_tamanhos(total: int, fracoes: list[float], tamanhos_fixos: list[int] | None) -> list[int]:
    if tamanhos_fixos is not None:
        valores = sorted({n for n in tamanhos_fixos if 0 < n <= total})
        if not valores:
            sys.exit(f"[erro] nenhum tamanho válido para dataset com {total} instâncias.")
        return valores
    return sorted({max(10, min(total, round(total * f))) for f in fracoes if f > 0})


def extrair_memoria_mb(stderr: str) -> float:
    for linha in stderr.splitlines():
        m_darwin = RE_RSS_DARWIN.search(linha)
        if m_darwin:
            return int(m_darwin.group(1)) / (1024.0 * 1024.0)
        m_linux = RE_RSS_LINUX.search(linha)
        if m_linux:
            return int(m_linux.group(1)) / 1024.0
    return 0.0


def executar_uma_vez(
    java: str,
    heap: str,
    classpath: str,
    classe: str,
    algoritmo: str,
    dataset: str,
    n: int,
    threads: str,
) -> tuple[str, str, str, str, str, float, str] | None:
    cmd_java = [java, f"-Xmx{heap}", "-cp", classpath, classe, algoritmo, dataset, str(n), threads]
    if sys.platform == "darwin" and Path("/usr/bin/time").exists():
        cmd = ["/usr/bin/time", "-l", *cmd_java]
    elif Path("/usr/bin/time").exists():
        cmd = ["/usr/bin/time", "-v", *cmd_java]
    else:
        cmd = cmd_java

    proc = subprocess.run(
        cmd,
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if proc.returncode != 0:
        print(
            f"[aviso] execução falhou (código {proc.returncode}) em {algoritmo} {dataset} n={n} k={threads}",
            flush=True,
        )
        for linha in proc.stderr.splitlines()[-10:]:
            print("  " + linha, flush=True)
        return None

    memoria_mb = extrair_memoria_mb(proc.stderr)
    for linha in proc.stdout.splitlines():
        if PREFIXO in linha:
            campos = linha[linha.index(PREFIXO) :].strip().split(",")[1:]
            if len(campos) != 6:
                print(f"[aviso] linha mal formada: {linha.strip()}", flush=True)
                return None
            alg, ds, n_str, k_str, tempo_ms, rmse = campos
            return (alg, ds, n_str, k_str, tempo_ms, memoria_mb, rmse)

    print(
        f"[aviso] nenhuma linha '{PREFIXO}' encontrada em {algoritmo} {dataset} n={n} k={threads}",
        flush=True,
    )
    return None


def preparar_csv(caminho: Path, cabecalho: tuple[str, ...], sobrescrever: bool) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    if sobrescrever or not caminho.exists():
        with caminho.open("w", encoding="utf-8", newline="") as arquivo:
            csv.writer(arquivo).writerow(cabecalho)


def carregar_contagens_par(caminho_csv: Path) -> Counter[tuple[str, str, str, str, int, str]]:
    contagem: Counter[tuple[str, str, str, str, int, str]] = Counter()
    if not caminho_csv.exists():
        return contagem
    with caminho_csv.open(encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            chave = (
                linha["familia"],
                linha["modo"],
                linha["algoritmo"],
                linha["dataset"],
                int(linha["n"]),
                linha["threads"],
            )
            contagem[chave] += 1
    return contagem


def carregar_contagens_threads(caminho_csv: Path) -> Counter[tuple[str, str, int, str]]:
    contagem: Counter[tuple[str, str, int, str]] = Counter()
    if not caminho_csv.exists():
        return contagem
    with caminho_csv.open(encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            chave = (
                linha["algoritmo"],
                linha["dataset"],
                int(linha["n"]),
                linha["threads"],
            )
            contagem[chave] += 1
    return contagem


def gerar_resumo_paralelizacao(caminho_bruto: Path, caminho_resumo: Path) -> None:
    dados: dict[tuple[str, str, int], dict[str, list[tuple[float, float, float, str, str]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    with caminho_bruto.open(encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            chave = (linha["familia"], linha["dataset"], int(linha["n"]))
            dados[chave][linha["modo"]].append(
                (
                    float(linha["tempo_ms"]),
                    float(linha["memoria_mb"]),
                    float(linha["rmse"]),
                    linha["algoritmo"],
                    linha["threads"],
                )
            )

    linhas_resumo: list[tuple] = []
    for (familia, ds, n), grupos in sorted(dados.items()):
        sem = grupos.get("sem_paralelizacao", [])
        com = grupos.get("com_paralelizacao", [])
        if not sem and not com:
            continue

        def stats(itens: list[tuple[float, float, float, str, str]]):
            if not itens:
                return (0.0, 0.0, 0.0, 0.0, 0.0)
            tempos = [x[0] for x in itens]
            mems = [x[1] for x in itens]
            rmses = [x[2] for x in itens]
            return (
                sum(tempos) / len(tempos),
                min(tempos),
                max(tempos),
                sum(mems) / len(mems),
                sum(rmses) / len(rmses),
            )

        t_sem_med, t_sem_min, t_sem_max, m_sem_med, rmse_sem = stats(sem)
        t_com_med, t_com_min, t_com_max, m_com_med, rmse_com = stats(com)
        speedup = (t_sem_med / t_com_med) if (t_sem_med > 0 and t_com_med > 0) else 0.0

        alg_sem, k_sem = (sem[0][3], sem[0][4]) if sem else ("", "")
        alg_com, k_com = (com[0][3], com[0][4]) if com else ("", "")

        linhas_resumo.append(
            (
                familia,
                ds,
                n,
                alg_sem,
                k_sem,
                alg_com,
                k_com,
                len(sem),
                len(com),
                f"{t_sem_med:.2f}",
                f"{t_sem_min:.2f}",
                f"{t_sem_max:.2f}",
                f"{t_com_med:.2f}",
                f"{t_com_min:.2f}",
                f"{t_com_max:.2f}",
                f"{speedup:.4f}",
                f"{m_sem_med:.2f}",
                f"{m_com_med:.2f}",
                f"{rmse_sem:.6f}",
                f"{rmse_com:.6f}",
            )
        )

    with caminho_resumo.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(CABECALHO_RESUMO_PAR)
        escritor.writerows(linhas_resumo)
    print(f"[ok] resumo salvo em {caminho_resumo}")


def gerar_resumo_threads(
    caminho_bruto: Path,
    caminho_resumo: Path,
    threads_ordem: list[str],
) -> None:
    nucleos_maquina = os.cpu_count() or 1
    dados: dict[tuple[str, str, int], dict[str, list[tuple[float, float, float]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    with caminho_bruto.open(encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo):
            chave = (linha["algoritmo"], linha["dataset"], int(linha["n"]))
            dados[chave][linha["threads"]].append(
                (
                    float(linha["tempo_ms"]),
                    float(linha["memoria_mb"]),
                    float(linha["rmse"]),
                )
            )

    linhas_resumo: list[tuple] = []
    for (alg, ds, n), por_thread in sorted(dados.items()):
        tempos_1 = [x[0] for x in por_thread.get("1", [])]
        media_base = (sum(tempos_1) / len(tempos_1)) if tempos_1 else None

        chaves_k = [k for k in threads_ordem if k in por_thread] + [
            k for k in sorted(por_thread) if k not in threads_ordem
        ]
        for k in chaves_k:
            itens = por_thread[k]
            tempos = [x[0] for x in itens]
            mems = [x[1] for x in itens]
            rmses = [x[2] for x in itens]
            t_med = sum(tempos) / len(tempos)
            m_med = sum(mems) / len(mems)
            rmse_med = sum(rmses) / len(rmses)
            nucleos_efetivos = nucleos_maquina if k == "*" else int(k)
            speedup = (media_base / t_med) if (media_base and t_med > 0) else 0.0
            eficiencia = (speedup / nucleos_efetivos) if (media_base and nucleos_efetivos > 0) else 0.0

            linhas_resumo.append(
                (
                    alg,
                    ds,
                    n,
                    k,
                    nucleos_efetivos,
                    len(itens),
                    f"{t_med:.2f}",
                    f"{min(tempos):.2f}",
                    f"{max(tempos):.2f}",
                    f"{speedup:.4f}",
                    f"{eficiencia:.4f}",
                    f"{m_med:.2f}",
                    f"{min(mems):.2f}",
                    f"{max(mems):.2f}",
                    f"{rmse_med:.6f}",
                )
            )

    with caminho_resumo.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(CABECALHO_RESUMO_THREADS)
        escritor.writerows(linhas_resumo)
    print(f"[ok] resumo salvo em {caminho_resumo}")


def rodar_experimento_paralelizacao(
    args: argparse.Namespace,
    java: str,
    classpath: str,
    totais: dict[str, int],
    pasta: Path,
) -> None:
    caminho_csv = pasta / "exp_paralelizacao.csv"
    caminho_resumo = pasta / "exp_paralelizacao_resumo.csv"
    preparar_csv(caminho_csv, CABECALHO_PAR, args.sobrescrever)
    contagem = (
        carregar_contagens_par(caminho_csv)
        if args.retomar and not args.sobrescrever
        else Counter()
    )

    print("\n=== Experimento A: Com vs Sem paralelização ===")
    for familia in args.algoritmos:
        if familia == "knn":
            modos = (
                ("sem_paralelizacao", "knnsequencial", "1"),
                ("com_paralelizacao", "knn", args.threads_par),
            )
        else:
            modos = (
                ("sem_paralelizacao", "rf", "1"),
                ("com_paralelizacao", "rf", args.threads_par),
            )

        for ds in args.datasets:
            tamanhos = calcular_tamanhos(totais[ds], args.fracoes_par, args.tamanhos)
            for modo, alg, k in modos:
                print(
                    f"\n[rodando] paralelizacao | {familia} ({modo}) | {alg} / {ds} (k={k})",
                    flush=True,
                )
                for n in tamanhos:
                    chave = (familia, modo, alg, ds, n, k)
                    ja_feitos = contagem[chave] if args.retomar else 0
                    faltam = max(0, args.repeticoes - ja_feitos)
                    for _ in range(faltam):
                        res = executar_uma_vez(
                            java, args.heap, classpath, args.classe, alg, ds, n, k
                        )
                        if res is None:
                            continue
                        alg_r, ds_r, n_str, k_str, tempo_ms, memoria_mb, rmse = res
                        contagem[chave] += 1
                        agora = datetime.now().isoformat(timespec="seconds")
                        with caminho_csv.open("a", encoding="utf-8", newline="") as arquivo:
                            csv.writer(arquivo).writerow(
                                (
                                    familia,
                                    modo,
                                    alg_r,
                                    ds_r,
                                    n_str,
                                    k_str,
                                    contagem[chave],
                                    tempo_ms,
                                    f"{memoria_mb:.2f}",
                                    rmse,
                                    agora,
                                )
                            )
                        print(
                            f"  {alg_r} {ds_r} n={n_str} k={k_str} rep={contagem[chave]}: "
                            f"{tempo_ms} ms | {memoria_mb:.2f} MB | rmse={rmse}",
                            flush=True,
                        )

    gerar_resumo_paralelizacao(caminho_csv, caminho_resumo)


def rodar_experimento_threads(
    args: argparse.Namespace,
    java: str,
    classpath: str,
    totais: dict[str, int],
    pasta: Path,
) -> None:
    caminho_csv = pasta / "exp_threads.csv"
    caminho_resumo = pasta / "exp_threads_resumo.csv"
    preparar_csv(caminho_csv, CABECALHO_THREADS, args.sobrescrever)
    contagem = (
        carregar_contagens_threads(caminho_csv)
        if args.retomar and not args.sobrescrever
        else Counter()
    )

    print("\n=== Experimento B: Diferentes números de threads ===")
    for alg in args.algoritmos:
        for ds in args.datasets:
            tamanhos = calcular_tamanhos(totais[ds], args.fracoes_threads, args.tamanhos)
            for k in args.threads:
                print(
                    f"\n[rodando] threads | {alg} / {ds} (k={k})",
                    flush=True,
                )
                for n in tamanhos:
                    chave = (alg, ds, n, k)
                    ja_feitos = contagem[chave] if args.retomar else 0
                    faltam = max(0, args.repeticoes - ja_feitos)
                    for _ in range(faltam):
                        res = executar_uma_vez(
                            java, args.heap, classpath, args.classe, alg, ds, n, k
                        )
                        if res is None:
                            continue
                        alg_r, ds_r, n_str, k_str, tempo_ms, memoria_mb, rmse = res
                        contagem[chave] += 1
                        agora = datetime.now().isoformat(timespec="seconds")
                        with caminho_csv.open("a", encoding="utf-8", newline="") as arquivo:
                            csv.writer(arquivo).writerow(
                                (
                                    alg_r,
                                    ds_r,
                                    n_str,
                                    k_str,
                                    contagem[chave],
                                    tempo_ms,
                                    f"{memoria_mb:.2f}",
                                    rmse,
                                    agora,
                                )
                            )
                        print(
                            f"  {alg_r} {ds_r} n={n_str} k={k_str} rep={contagem[chave]}: "
                            f"{tempo_ms} ms | {memoria_mb:.2f} MB | rmse={rmse}",
                            flush=True,
                        )

    gerar_resumo_threads(caminho_csv, caminho_resumo, args.threads)


def main() -> int:
    args = parse_args()
    sbt, java = localizar_ferramentas()
    classpath = obter_classpath(sbt)
    pasta = RAIZ / args.pasta_saida
    totais = {ds: contar_instancias(ds) for ds in args.datasets}

    print("[info] total de instâncias por dataset:")
    for ds, total in totais.items():
        print(f"  {ds}: {total}")

    inicio = time.monotonic()

    if args.modo in ("paralelizacao", "todos"):
        rodar_experimento_paralelizacao(args, java, classpath, totais, pasta)

    if args.modo in ("threads", "todos"):
        rodar_experimento_threads(args, java, classpath, totais, pasta)

    decorrido = time.monotonic() - inicio
    print(f"\n[ok] experimentos finalizados em {decorrido / 60.0:.2f} min ({decorrido:.1f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
