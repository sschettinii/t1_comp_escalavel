# Paralelização KNN x Random Forest
### Trabalho de Computação Escalável - Regressão

**Integrantes:**
- **Random Forest:** André Tomonaga Schettini e Vitor da Costa Garcia
- **KNN:** Leonardo Ryoichi Yakushijin Taniguti e Vinicius Yudi Oya

---

## Download dos dados

Para realizar o download e a preparação dos dados utilizados no trabalho, execute na raiz do projeto:

```bash
python3 download_data.py
```

Os conjuntos serão baixados e preparados automaticamente, e então serão salvos na pasta `data/`

## Conjuntos de dados utilizados

- **3D Road Network:** utiliza longitude e latitude para prever a altitude de pontos de uma malha rodoviária. Tem 434.874 linhas no total e apenas 2 atributos (lat, lon).

- **SGEMM GPU Kernel Performance:** utiliza 14 configurações de execução para prever o tempo médio de processamento de uma multiplicação de matrizes. Tem 241.600 linhas no total e 14 atributos (configurações).

## Testes de escalabilidade

Para a execução dos testes, é necessário o Java 17+, sbt e Python instalados, além da biblioteca `matplotlib`. Execute na raiz do projeto:

```bash
python3 scripts/experimentos_completos.py --sobrescrever
python3 scripts/graficos_experimentos.py
```

- `scripts/experimentos_completos.py`: 
  1. Com vs. sem paralelização (10% a 100% de cada dataset, em 10 passos): knnsequencial vs. knn (local[*]) e rf (local[1]) vs. rf (local[*]).
  2. Variação do número de threads (1, 2, 4, 8, *) em 10%, 25%, 50%, 75% e 100% de cada dataset.
- `scripts/graficos_experimentos.py`: lê os CSVs gerados e salva os gráficos de tempo, speedup e memória em `resultados/graficos/`.

Os dois algoritmos são chamados pela mesma interface, runMain Main <algoritmo> <dataset> <n> [threads] (algoritmo knn ou rf, dataset road ou sgemm), e terminam imprimindo uma linha no mesmo formato:

```
RESULTADO,<algoritmo>,<dataset>,<n>,<threads>,<tempo_ms>,<rmse>
```

Obs 1: O tempo medido não inclui a leitura do CSV nem a inicialização do Spark.

Obs 2: A compilação é feita automaticamente pelo sbt ao executar os testes de escalabilidade (baixa dependências, incluindo o Spark). Para compilar manualmente:

```bash
sbt compile
sbt "runMain Main rf road 10000"        # uma execução isolada do random forest
sbt "runMain Main knn sgemm 50000 8"    # knn com 8 threads
```

## Setup

- Spark local (`local[k]`), com driver e executores na mesma JVM usando `k` threads locais (`local[*]` usa todos os núcleos disponíveis).
- Scala 2.13.18, Apache Spark 4.2.0, sbt 1.12.15 e Java 24.
- Memória da JVM `-Xmx4g` (4 GB), configurado no `build.sbt` e nos scripts de experimento.
- Máquina utilizada nos resultados finais: MacBook Pro com processador Apple M4, 10 núcleos físicos e 16 GB de memória RAM unificada.

## Declaração de uso de IA Generativa

Foi utilizada IA generativa para:

- implementar a ingestão inicial dos arquivos em `download_data.py`;
- implementar a leitura inicial dos CSVs em `src/main/scala/Dados.scala`;
- implementar a automação dos testes de escalabilidade em `scripts/testes_escalabilidade.py` e `scripts/experimentos_completos.py`;
- implementar a geração dos gráficos em `scripts/grafico_escalabilidade.py` e `scripts/graficos_experimentos.py`;

Não foi utilizada IA generativa na implementação dos algoritmos.