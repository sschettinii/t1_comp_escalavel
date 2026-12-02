package randomforest
import org.apache.spark.SparkContext
import scala.util.Random

case class DadosTreinoBroadcast(
    faixas: Array[Array[Int]],
    cortes: Array[Array[Double]],
    alvos: Array[Double]
)

case class RandomForest(arvores: Array[ArvoreRegressao]) {
    def prever(x: Array[Double]): Double = {
        var soma = 0.0
        var i = 0
        while (i < arvores.length) {
            soma += arvores(i).prever(x)
            i += 1
        }
        soma / arvores.length
    }

    def preverTodos(xTeste: Array[Array[Double]]): Array[Double] = {
        val previsoes = new Array[Double](xTeste.length)
        var i = 0
        while (i < xTeste.length) {
            previsoes(i) = prever(xTeste(i))
            i += 1
        }
        previsoes
    }

    def calcularRmse(xTeste: Array[Array[Double]], yTeste: Array[Double]): Double = {
        var somaErrosQuadrado = 0.0
        var i = 0
        while (i < yTeste.length) {
            val erro = prever(xTeste(i)) - yTeste(i)
            somaErrosQuadrado += erro * erro
            i += 1
        }
        math.sqrt(somaErrosQuadrado / yTeste.length)
    }
}

object RandomForest {
    def treinar(
        sc: SparkContext,
        xTreino: Array[Array[Double]],
        yTreino: Array[Double],
        parametros: Parametros = Parametros()
    ): RandomForest = { 
        val discretizados = Discretizador.discretizar(xTreino, parametros.numFaixas)
        val bcDados = sc.broadcast(
            DadosTreinoBroadcast(discretizados.faixas, discretizados.cortes, yTreino)
        )
        val numParticoes = math.min(parametros.numArvores, math.max(1, sc.defaultParallelism * 2))

        try {
            val arvores = sc
                .parallelize(0 until parametros.numArvores, numParticoes)
                .map { idArvore =>
                    val dados = bcDados.value
                    val rng = new Random(parametros.semente + idArvore)
                    val indices = if (parametros.usarBootstrap) 
                        Bootstrap.sortearIndices(dados.alvos.length, rng)
                        else Bootstrap.todosIndices(dados.alvos.length)
                    
                    ArvoreRegressao.treinar(
                        dados.faixas,
                        dados.alvos,
                        indices,
                        dados.cortes,
                        parametros,
                        rng
                    )
                }
                .collect()
            RandomForest(arvores)
        } finally {
            bcDados.unpersist()
        }
    }
}