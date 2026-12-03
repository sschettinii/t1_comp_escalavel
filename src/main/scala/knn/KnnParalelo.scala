// Aqui, a diferença do sequencial vai ser que, ao invés de apenas um core prever os pontos de teste
// um por um, ele deve dividir esse ponto em todos os core, onde cada core prevê a sua parte ao mesmo
// tempo, e no final junta os erros numa RMSE apenas, que DEVE ser igual ao resultado obtido pelo
// kNN Sequencial, apenas o tempo de execução que deve mudar aqui

package knn
import org.apache.spark.SparkContext

case class TreinoBroadcast(
    x: Array[Array[Double]],
    y: Array[Double]
)

object KnnParalelo {
    def calcularRmse(
        sc: SparkContext,
        xTreino: Array[Array[Double]],
        yTreino: Array[Double],
        xTeste: Array[Array[Double]],
        yTeste: Array[Double],
        k: Int
    ): Double = {
        // manda uma cópia do treino pra cada core, acontece uma vez só
        val bcDados = sc.broadcast(TreinoBroadcast(xTreino, yTreino))
        // sendo 1 partição por core, defaultparallelism vai ser igual ao número de threads do PC
        val numParticoes = math.max(1, sc.defaultParallelism)

        try {
            val somaErrosQuadrado = sc
                // junta cada ponto de teste com seu alvo e tb divide esses pares entre as partições
                .parallelize(xTeste.zip(yTeste), numParticoes)
                // o map pra cada core prever seus respectivos pontos e devolver o erro de cada
                .map { case (ponto, alvo) =>
                    val dados = bcDados.value
                    val previsto = Vizinhos.preverPonto(ponto, dados.x, dados.y, k)
                    val erro = previsto - alvo
                    erro * erro
                }
                .sum()

            // aqui é o RMSE, que é pra dar o mesmo valor do knn sequencial. 
            math.sqrt(somaErrosQuadrado / yTeste.length)

        } finally {
            // pra liberar as cópias do treino 
            bcDados.unpersist()
        }
    }
}