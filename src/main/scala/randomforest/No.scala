package randomforest

sealed trait No

case class Folha(previsao: Double) extends No

case class NoInterno(
    indiceAtributo: Int,
    valorCorte: Double,
    esquerda: No,
    direita: No
) extends No