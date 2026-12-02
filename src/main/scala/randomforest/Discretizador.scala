package randomforest

case class DadosDiscretizados(
    faixas: Array[Array[Int]],
    cortes: Array[Array[Double]]
)

object Discretizador {
    def discretizar(x: Array[Array[Double]], numFaixas: Int): DadosDiscretizados = {
        val n = x.length
        val d = x(0).length
        val cortes = Array.tabulate(d) { j =>
            var minVal = x(0)(j)
            var maxVal = x(0)(j)
            var i = 1
            while (i < n) {
                val v = x(i)(j)
                if (v < minVal) minVal = v
                if (v > maxVal) maxVal = v
                i += 1
            }

            if (minVal == maxVal) {
                Array.empty[Double]
            } else {
                val largura = (maxVal - minVal) / numFaixas
                Array.tabulate(numFaixas - 1)(k => minVal + (k + 1) * largura)
            }
        }

        val faixas = Array.tabulate(n) { i =>
            Array.tabulate(d) { j =>
                encontrarFaixa(x(i)(j), cortes(j))
            }
        }
        DadosDiscretizados(faixas, cortes)
    }

    def encontrarFaixa(valor: Double, cortesColuna: Array[Double]): Int = {
        var esq = 0
        var dir = cortesColuna.length
        while (esq < dir) {
            val meio = (esq + dir) >>> 1
            if (valor <= cortesColuna(meio)) dir = meio
            else esq = meio + 1
        }
        esq
    }
}
