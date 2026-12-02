package knn

object Distancia { 
    // distância euclidiana entre dois pontos
    def euclidiana(a: Array[Double], b: Array[Double]): Double = {
        var soma = 0.0
        for (i <- 0 until a.length) {
            val diferenca = a(i) - b(i)
            soma += diferenca * diferenca
        }
        math.sqrt(soma)
    }
}