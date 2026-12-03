package randomforest
import scala.util.Random

case class ArvoreRegressao(raiz: No) {
    def prever(x: Array[Double]): Double = {
        def descer(no:No): Double = no match{
            case Folha(previsao) => previsao
            case NoInterno(indiceAtributo, valorCorte, esquerda, direita) =>
                if (x(indiceAtributo) <= valorCorte) descer(esquerda) else descer(direita)
        }
        descer(raiz)
    }
}

object ArvoreRegressao {
    def treinar(
        features: Array[Array[Double]],
        alvos: Array[Double],
        indices: Array[Int],
        parametros: Parametros,
        rng: Random
    ): ArvoreRegressao = {
        val numAtributos = features(0).length
        val kAtributos = parametros.atributosPorCorte.getOrElse(math.max(1, math.sqrt(numAtributos).toInt)).min(numAtributos)

        def construirNo(indicesNo: Array[Int], profundidade: Int): No = {
            val atingiuProfundidade = parametros.profundidadeMaxima.exists(profundidade >= _)
            if (indicesNo.length < parametros.minAmostrasDivisao ||
                indicesNo.length < 2 * parametros.minAmostrasFolha ||
                atingiuProfundidade
            ) { 
                return Folha(calcularMedia(alvos, indicesNo))
            }

            val atributosSorteados = sortearAtributos(numAtributos, kAtributos, rng)
            Divisao.acharMelhorCorte(features, alvos, indicesNo, atributosSorteados, parametros.minAmostrasFolha) match {
                case None => Folha(calcularMedia(alvos, indicesNo))
                case Some(corte) => val (indicesEsq, indicesDir) = particionar(
                    indicesNo,
                    features,
                    corte.indiceAtributo,
                    corte.valorCorte
                )

                if (indicesEsq.isEmpty || indicesDir.isEmpty) { 
                    Folha(calcularMedia(alvos, indicesNo))
                } else {
                    val esquerda = construirNo(indicesEsq, profundidade + 1)
                    val direita = construirNo(indicesDir, profundidade + 1)
                    NoInterno(corte.indiceAtributo, corte.valorCorte, esquerda, direita)
                }
            }
        }
        ArvoreRegressao(construirNo(indices, 0))
    }

    def calcularMedia(alvos: Array[Double], indices: Array[Int]): Double = {
        if (indices.isEmpty) return 0.0
        var soma = 0.0
        var i = 0
        while (i < indices.length) {
            soma += alvos(indices(i))
            i += 1
        }
        soma / indices.length
    }

    def sortearAtributos(total: Int, k: Int, rng: Random): Array[Int] = {
        val todos = Array.tabulate(total)(identity)
        if (k >= total) return todos
        val resultado = new Array[Int](k)
        var i = 0
        while (i < k) {
            val j = i + rng.nextInt(total - i)
            val tmp = todos(i)
            todos(i) = todos(j)
            todos(j) = tmp
            resultado(i) = todos(i)
            i += 1
        }
        resultado
    }

    def particionar(
        indices: Array[Int],
        features: Array[Array[Double]],
        indiceAtributo: Int,
        valorCorte: Double
    ): (Array[Int], Array[Int]) = {
        var contEsq = 0
        var i = 0

        while (i < indices.length) {
            if (features(indices(i))(indiceAtributo) <= valorCorte) contEsq += 1
            i += 1
        }

        val esq = new Array[Int](contEsq)
        val dir = new Array[Int](indices.length - contEsq)
        var pe = 0
        var pd = 0
        i = 0
        while (i < indices.length) {
            val idx = indices(i)
            if (features(idx)(indiceAtributo) <= valorCorte) {
                esq(pe) = idx
                pe += 1
            } else {
                dir(pd) = idx
                pd += 1
            }
            i += 1
        }
        (esq, dir)
    }
}