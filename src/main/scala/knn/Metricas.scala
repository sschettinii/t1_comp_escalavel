package knn

object Metricas {
    // RMSE
    def rmse(previsto: Array[Double], real: Array[Double]): Double = {
        var soma = 0.0
        for (i <- 0 until previsto.length) {
            val erro = previsto(i) - real(i)
            soma += erro * erro
        }
        math.sqrt(soma / previsto.length)
    }
}