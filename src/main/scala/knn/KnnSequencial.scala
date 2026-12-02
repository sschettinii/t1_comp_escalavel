package knn

object KnnSequencial {
    def calcularRMSE(xTreino: Array[Array[Double]], yTreino: Array[Double],
    xTeste: Array[Array[Double]], yTeste: Array[Double], k: Int): Double = {

        // prevê cada ponto de teste e calcula o RMSE
        val previsoes = new Array[Double](xTeste.length)
        for (i <- 0 until xTeste.length) {
            previsoes(i) = Vizinhos.preverPonto(xTeste(i), xTreino, yTreino, k)
        }
        Metricas.rmse(previsoes, yTeste)
    }
}