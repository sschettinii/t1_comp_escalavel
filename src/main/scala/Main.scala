import org.apache.spark.sql.SparkSession
import randomforest.{Parametros, RandomForest}
import knn.{KnnParalelo, KnnSequencial}
import java.util.Locale

object Main {
    def main(args: Array[String]): Unit = {
        val algoritmo = args(0).toLowerCase
        val dataset = args(1).toLowerCase
        val n = args(2).toInt
        val kThreads = if (args.length >= 4) args(3) else "*"

        val spark = SparkSession.builder()
            .appName(s"t1-comp-escalavel-$algoritmo-$dataset-$n-k$kThreads")
            .master(s"local[$kThreads]")
            .getOrCreate()
        
        try {
            val caminho = Dados.caminhoDataset(dataset)
            val (x, y) = Dados.lerCsv(caminho, n, embaralhar = true, semente = 42L)
            val nTreino = (n * 0.8).toInt
            val xTreino = x.slice(0, nTreino)
            val yTreino = y.slice(0, nTreino)
            val xTeste = x.slice(nTreino, n)
            val yTeste = y.slice(nTreino, n)

            val inicio = System.nanoTime()

            val rmse = algoritmo match {
                case "rf" => 
                    val params = Parametros(
                                        numArvores = 100,
                                        profundidadeMaxima = Some(14),
                                        minAmostrasDivisao = 2,
                                        minAmostrasFolha = 5,
                                        numFaixas = 32,
                                        semente = 42L
                                )
                    val modelo = RandomForest.treinar(spark.sparkContext, xTreino, yTreino, params)
                    modelo.calcularRmse(xTeste, yTeste)

                case "knnsequencial" =>
                    val k = 5
                    KnnSequencial.calcularRmse(xTreino, yTreino, xTeste, yTeste, k)

                case "knn" =>
                    val k = 5
                    KnnParalelo.calcularRmse(spark.sparkContext, xTreino, yTreino, xTeste, yTeste, k)
            }

            val tempo = (System.nanoTime() - inicio) / 1e6

            println(String.format(
                Locale.US,
                "RESULTADO,%s,%s,%s,%d,%.2f,%.6f",
                algoritmo, dataset, Int.box(n), Int.box(kThreads), Double.box(tempo), Double.box(rmse)
            ))
        } finally {
            spark.stop()
        }
    }
}