# Paralelização KNN x RandomForest
### Trabalho de Computação Escalável - Regressão

---

## Download dos dados

Para realizar o download e preparação dos dados utilizados no trabalho, execute na raiz do projeto:

```bash
python3 download_data.py
```

Os conjuntos serão baixados e preparados automaticamente, e então serão salvos na pasta `data/`

## Conjutos de dados utilizados

- **3D Road Network:** utiliza longitude e latitude para prever a altitude de pontos de uma malha rodoviária. Tem 434.874 linhas no total e apenas 2 atributos (lat, lon).

- **SGEMM GPU Kernel Performance:** utiliza 14 configurações de execução para prever o tempo médio de processamento de uma multiplicação de matrizes. Tem 241.600 linhas no total e 14 atributos (configurações).

## Testes de escalabilidade

Para a execução dos testes, é necessário o sbt e Python instalados, além da biblioteca `matplotlib`. Execute na raiz do projeto:

```bash
python3 scripts/testes_escalabilidade.py
python3 scripts/grafico_escalabilidade.py --segundos
```

O script de teste de escalabilidade (`testes_escalabilidade.py`) roda ambos os algoritmos implementados, em cada conjunto de dados, em passos de 10 mil instâncias por execução, até um máximo de 150 mil instâncias, e salva o tempo de cada execução em `resultados/tempos.csv`

O script de geração de gráficos (`grafico_escalabilidade.py`) utiliza os dados gerados pelo teste de escalabilidade para plotar um gráfico de escalabilidade por conjunto de dados, mostrando o tempo de execução de cada algoritmo.

Os dois algoritmos são chamados pela mesma interface, `runMain Main <algoritmo> <dataset> <n> [threads]` (algoritmo `knn` ou `rf`, dataset `road` ou `sgemm`), e terminam imprimindo uma linha no mesmo formato:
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
- Spark em modo local (`local[k]`): uma JVM, com threads como executores.
- Spark 4.2.0, Scala 2.13.18, sbt 1.12.15 e **Java 17 ou mais**.
- `-Xmx4g` (no `build.sbt`), igual para os dois algoritmos.
- Máquina utilizada nos resultados finais: {PREENCHER COM CPU, NUCLEOS E MEMORIA RAM JÁ É O SUFICIENTE}

## Declaração de uso de IA Generativa

Foi utilizada IA generativa para:

- implementar a ingestão inicial dos arquivos em `download_data.py`;
- implementar a leitura inicial dos CSVs em `src/main/scala/Dados.scala`;
- implementar a automação dos testes de escalabilidade em `scripts/testes_escalabilidade.py`;
- implementar a geração dos gráficos em `scripts/grafico_escalabilidade.py`;
- preparar o material de estudo da linguagem Scala da branch `estudos-scala`: enunciados dos exercícios (as respostas são dos integrantes), notas e scripts do ambiente Jupyter;

Não foi utilizada IA generativa na implementação dos algoritmos.