package knn

object Vizinhos {

// função pra prever o alvo de um ponto, ou seja, o cálculo da distância
// dele pra todos os pontos do treino, pegar os k mais próximos e tirar a média dos alvos
    def preverPonto(ponto: Array[Double], xTreino: Array[Array[Double]],
                    yTreino: Array[Double], k: Int): Double = {

        // distancia do ponto para os outros pontos
        val distancias = new Array[Double](xTreino.length)
        for (i <- 0 until xTreino.length) {
            distancias(i) = Distancia.euclidiana(ponto, xTreino(i))
        }

        val escolhido = new Array[Boolean](xTreino.length)
        var somaAlvos = 0.0
        for (vizinho <- 0 until k) {
            var maisProximo = -1
            for (i <- 0 until distancias.length) {
                if (!escolhido(i) && (maisProximo == -1 || distancias(i) < distancias(maisProximo))) {
                    maisProximo = i
                }
            }
            escolhido(maisProximo) = true
            somaAlvos += yTreino(maisProximo)
        }

        // A previsao eh a media dos alvos do k viizinhos
        somaAlvos / k
    }
}
    