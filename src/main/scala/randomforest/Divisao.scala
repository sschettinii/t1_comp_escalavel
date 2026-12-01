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
    faixaCorte: Int,
    ganho: Double
)

object Divisao {
    def acharMelhorCorte(
        faixas: Array[Array[Int]],
        alvos: Array[Double],
        indices: Array[Int],
        cortes: Array[Array[Double]],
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
            val cortesAtributo = cortes(atributo)
            val numFaixas = cortesAtributo.length + 1
            val histograma = Array.fill(numFaixas)(Estatisticas.Zero)
            var k = 0

            while(k < indices.length) {
                val idx = indices(k)
                val f = faixas(idx)(atributo)
                histograma(f) = histograma(f).adicionar(alvos(idx))
                k += 1
            }

            var esquerda = Estatisticas.Zero
            var f = 0

            while(f < cortesAtributo.length) {
                esquerda = esquerda + histograma(f)
                val direita = total - esquerda

                if(esquerda.quantidade >= minAmostrasFolha && direita.quantidade >= minAmostrasFolha) {
                    val varianciaPonderada = (esquerda.quantidade / nTotal) * esquerda.variancia + (direita.quantidade / nTotal) * direita.variancia
                    val ganho = varianciaTotal - varianciaPonderada

                    if (ganho > melhorGanho) {
                        melhorGanho = ganho
                        melhorCorte = Some(Corte(atributo, cortesAtributo(f), f, ganho))
                    }
                }
                f += 1
            }
            a += 1
        }
        melhorCorte
    }
}
