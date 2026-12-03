package randomforest

case class Estatisticas(
    quantidade: Long,
    soma: Double,
    somaQuadrados: Double
) {

    def +(outra: Estatisticas): Estatisticas =
        Estatisticas(
            quantidade + outra.quantidade,
            soma + outra.soma,
            somaQuadrados + outra.somaQuadrados
        )

    def -(outra: Estatisticas): Estatisticas =
        Estatisticas(
            quantidade - outra.quantidade,
            soma - outra.soma,
            somaQuadrados - outra.somaQuadrados
        )

    def adicionar(alvo: Double): Estatisticas =
        Estatisticas(
            quantidade + 1,
            soma + alvo,
            alvo * alvo + somaQuadrados
        )

    def media: Double =
        if (quantidade == 0L) 0.0 else soma / quantidade

    def variancia: Double =
        if (quantidade == 0L) 0.0 else math.max(0.0, somaQuadrados / quantidade - media * media)
}

object Estatisticas {
    val Zero: Estatisticas = Estatisticas(0L, 0.0, 0.0)
}

case class Corte(
    indiceAtributo: Int,
    valorCorte: Double,
    ganho: Double
)

object Divisao {
    def acharMelhorCorte(
        features: Array[Array[Double]],
        alvos: Array[Double],
        indices: Array[Int],
        atributos: Array[Int],
        minAmostrasFolha: Int
    ): Option[Corte] = {
        var total = Estatisticas.Zero
        var i = 0
        while (i < indices.length) {
            total = total.adicionar(alvos(indices(i)))
            i += 1
        }

        val varianciaTotal = total.variancia
        if (total.quantidade < 2L * minAmostrasFolha || varianciaTotal <= 0.0) return None
        var melhorCorte: Option[Corte] = None
        var melhorGanho = 0.0
        val nTotal = total.quantidade.toDouble
        var a = 0

        while (a < atributos.length) {
            val atributo = atributos(a)
            val ordenados = indices.sortBy(idx => features(idx)(atributo))
            var esquerda = Estatisticas.Zero
            var k = 0

            while (k < ordenados.length - 1) {
                val idxAtual = ordenados(k)
                val idxProximo = ordenados(k + 1)
                esquerda = esquerda.adicionar(alvos(idxAtual))

                val valorAtual = features(idxAtual)(atributo)
                val valorProximo = features(idxProximo)(atributo)

                if (valorAtual < valorProximo) {
                    val direita = total - esquerda

                    if (esquerda.quantidade >= minAmostrasFolha && direita.quantidade >= minAmostrasFolha) {
                        val varianciaPonderada = (esquerda.quantidade / nTotal) * esquerda.variancia + (direita.quantidade / nTotal) * direita.variancia
                        val ganho = varianciaTotal - varianciaPonderada

                        if (ganho > melhorGanho) {
                            melhorGanho = ganho
                            val valorCorte = (valorAtual + valorProximo) * 0.5
                            melhorCorte = Some(Corte(atributo, valorCorte, ganho))
                        }
                    }
                }
                k += 1
            }
            a += 1
        }
        melhorCorte
    }
}
