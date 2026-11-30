// Leitura dos arquivos CSV
object KnnSequencial {

    
    def distancia(a: Array[Double], b: Array[Double]): Double = {
    var soma = 0.0
    for (i <- 0 until a.length) {
        val diferenca = a(i) - b(i)
        soma += diferenca * diferenca
    }
    math.sqrt(soma)
}
    def main(args: Array[String]): Unit = {
        val (x, y) = Dados.lerCsv(Dados.caminhoDataset("road"), 2000)
        println(s"${x.length} pontos; primeiro: (${x(0).mkString(", ")}) -> ${y(0)}")

        // separando treino e teste
        val corte = (x.length * 0.8).toInt
        println(s"Corte:$corte")
        val (xTreino, xTeste) = x.splitAt(corte)
        val (yTreino, yTeste) = y.splitAt(corte)
        println(s"Treino: ${xTreino.length} pontos | Teste: ${xTeste.length} pontos")

        // conferindo se a funcao da distancia funcionando
        println(s"Distância de teste: ${distancia(Array(0.0, 0.0), Array(3.0, 4.0))}")
    }

}