package knn

object KnnSequencial {
    def calcularRmse(xTreino: Array[Array[Double]], yTreino: Array[Double],
    xTeste: Array[Array[Double]], yTeste: Array[Double], k: Int): Double = {
        val previsoes = new Array[Double](xTeste.length)
        for (i <- 0 until xTeste.length) {
            previsoes(i) = Vizinhos.preverPonto(xTeste(i), xTreino, yTreino, k)
        }
        Metricas.rmse(previsoes, yTeste)
    }
}