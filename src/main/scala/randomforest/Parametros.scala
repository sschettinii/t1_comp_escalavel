package randomforest

case class Parametros(
    numArvores: Int = 100,
    profundidadeMaxima: Option[Int] = None,
    minAmostrasDivisao: Int = 2,
    atributosPorCorte: Option[Int] = None,
    usarBootstrap: Boolean = true,
    minAmostrasFolha: Int = 1,
    semente: Long = 42L,
    numFaixas: Int = 32
)