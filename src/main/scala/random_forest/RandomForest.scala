import org.apache.spark.sql.SparkSession
import scala.concurrent.{Await, Future}
import scala.concurrent.ExecutionContext.Implicits.global
import scala.concurrent.duration.Duration
import scala.util.Random

sealed trait Node
case class Leaf(v: Double) extends Node
case class Split(f: Int, t: Double, l: Node, r: Node) extends Node

// Random Forest de regressão, critério MAE (cada nó prevê a mediana).
// O código de construção da árvore é o mesmo nos três modos; só muda onde há paralelismo:
//   seq   : nada em paralelo
//   tree  : cada árvore inteira é uma tarefa do Spark
//   split : árvores em sequência, mas os dois filhos de cada nó são construídos em paralelo (Future)
object RF {
  val maxDepth = 10
  val minLeaf = 5

  def median(y: Array[Double], idx: Array[Int]): Double = idx.map(y).sorted.apply(idx.length / 2)

  def mae(y: Array[Double], idx: Array[Int]): Double = {
    val m = median(y, idx)
    idx.map(i => math.abs(y(i) - m)).sum
  }

  // Testa 8 limiares por feature, em 1/3 das features sorteadas. Devolve (feature, limiar).
  def bestSplit(X: Array[Array[Double]], y: Array[Double], idx: Array[Int], rnd: Random): Option[(Int, Double)] = {
    val nf = X(0).length
    val feats = rnd.shuffle((0 until nf).toList).take(math.max(1, nf / 3))
    var best: Option[(Int, Double)] = None
    var bestCost = Double.MaxValue
    for (f <- feats) {
      val vals = idx.map(i => X(i)(f)).distinct.sorted
      for (t <- (1 to 8).map(k => vals(k * (vals.length - 1) / 9)).distinct) {
        val (l, r) = idx.partition(i => X(i)(f) <= t)
        if (l.length >= minLeaf && r.length >= minLeaf) {
          val cost = mae(y, l) + mae(y, r)
          if (cost < bestCost) { bestCost = cost; best = Some((f, t)) }
        }
      }
    }
    best
  }

  // A semente de cada nó deriva da do pai, então os três modos geram exatamente as mesmas árvores
  def build(X: Array[Array[Double]], y: Array[Double], idx: Array[Int], depth: Int, seed: Long, par: Boolean): Node = {
    if (depth >= maxDepth || idx.length < 2 * minLeaf) return Leaf(median(y, idx))
    bestSplit(X, y, idx, new Random(seed)) match {
      case None => Leaf(median(y, idx))
      case Some((f, t)) =>
        val (li, ri) = idx.partition(i => X(i)(f) <= t)
        if (par) {
          val left = Future(build(X, y, li, depth + 1, seed * 2 + 1, par))
          val right = build(X, y, ri, depth + 1, seed * 2 + 2, par)
          Split(f, t, Await.result(left, Duration.Inf), right)
        } else {
          Split(f, t, build(X, y, li, depth + 1, seed * 2 + 1, par), build(X, y, ri, depth + 1, seed * 2 + 2, par))
        }
    }
  }

  def fitTree(X: Array[Array[Double]], y: Array[Double], seed: Long, par: Boolean): Node = {
    val rnd = new Random(seed)
    val boot = Array.fill(X.length)(rnd.nextInt(X.length)) // bootstrap: n sorteios com reposição
    build(X, y, boot, 0, seed, par)
  }

  def predict(n: Node, x: Array[Double]): Double = n match {
    case Leaf(v) => v
    case Split(f, t, l, r) => if (x(f) <= t) predict(l, x) else predict(r, x)
  }

  // uso: runMain RF <seq|tree|split> <road|sgemm> <n> [nArvores]
  def main(args: Array[String]): Unit = {
    val modo = args(0)
    val nTrees = if (args.length > 3) args(3).toInt else 20
    val (xs, ys) = Dados.lerCsv(Dados.caminhoDataset(args(1)), args(2).toInt)
    val nTreino = xs.length * 8 / 10
    val (xtr, xte) = xs.splitAt(nTreino)
    val (ytr, yte) = ys.splitAt(nTreino)

    val spark = SparkSession.builder().appName("RF").master("local[*]").getOrCreate()
    val sc = spark.sparkContext

    val t0 = System.nanoTime()
    val trees: Seq[Node] = modo match {
      case "seq" => (0 until nTrees).map(s => fitTree(xtr, ytr, s, false))
      case "split" => (0 until nTrees).map(s => fitTree(xtr, ytr, s, true))
      case "tree" =>
        val data = sc.broadcast((xtr, ytr))
        sc.parallelize(0 until nTrees, nTrees).map(s => fitTree(data.value._1, data.value._2, s, false)).collect().toSeq
    }
    val ms = (System.nanoTime() - t0) / 1000000

    val pred = xte.map(x => trees.map(t => predict(t, x)).sum / trees.length)
    val rmse = math.sqrt(pred.zip(yte).map { case (p, a) => (p - a) * (p - a) }.sum / yte.length)
    println(s"RESULTADO,rf-$modo,${args(1)},${args(2)},$ms,$rmse")
    spark.stop()
  }
}
