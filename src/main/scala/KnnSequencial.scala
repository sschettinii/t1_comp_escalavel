// Leitura dos arquivos CSV
object KnnSequencial {

    // função da distancia euclidiana
    def distancia(a: Array[Double], b: Array[Double]): Double = {
        var soma = 0.0
        for (i <- 0 until a.length) {
            val diferenca = a(i) - b(i)
            soma += diferenca * diferenca
        }
        math.sqrt(soma)
    }

    // preve o alvo de um ponto: média dos alvos dos k pontos de treino mais próximos
    def preverPonto(ponto: Array[Double], xTreino: Array[Array[Double]],
                    yTreino: Array[Double], k: Int): Double = {
        // distancia do ponto para os outros pontos
        val distancias = new Array[Double](xTreino.length)
        for (i <- 0 until xTreino.length) {
            distancias(i) = distancia(ponto, xTreino(i))
        }

        // escolhe os k mais próximos: k vezes, procura a menor distância
        // que ainda não foi escolhida e soma o alvo desse ponto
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

        //previsao é a media dos alvos do k viizinhos
        somaAlvos / k
    }

    // funcao RMSE (Erro quadrático médio)
    def rmse(previsto: Array[Double], real: Array[Double]): Double = {
        var soma = 0.0
        for (i <- 0 until previsto.length) {
            val erro = previsto(i) - real(i)
            soma += erro * erro
        }
        math.sqrt(soma / previsto.length)
    }

    def main(args: Array[String]): Unit = {
        val k = 5
        val (x, y) = Dados.lerCsv(Dados.caminhoDataset("road"), 2000)
        println(s"${x.length} pontos; primeiro: (${x(0).mkString(", ")}) -> ${y(0)}")

        // Separar em treino e teste
        val corte = (x.length * 0.8).toInt
        val (xTreino, xTeste) = x.splitAt(corte)
        val (yTreino, yTeste) = y.splitAt(corte)
        println(s"Treino: ${xTreino.length} pontos | Teste: ${xTeste.length} pontos")

        // prever todos os pontos de treino e calcular o erro, já pensando no calculo 
        val inicio = System.nanoTime()
        val previsoes = new Array[Double](xTeste.length)
        for (i <- 0 until xTeste.length) {
            previsoes(i) = preverPonto(xTeste(i), xTreino, yTreino, k)
        }
        val erro = rmse(previsoes, yTeste)
        val tempoMs = (System.nanoTime() - inicio) / 1e6

        println(f"RMSE do KNN (k = $k): $erro%.4f")
        println(f"Tempo: $tempoMs%.1f ms")
        for (i <- 0 until 3) {
            println(f"  teste $i: previsto ${previsoes(i)}%.2f | real ${yTeste(i)}%.2f")
        }
    }

}