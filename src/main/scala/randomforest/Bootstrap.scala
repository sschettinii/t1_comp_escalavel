package randomforest
import scala.util.Random

object Bootstrap {
  def sortearIndices(n: Int, rng: Random): Array[Int] = {
    Array.fill(n)(rng.nextInt(n))
  }

  def todosIndices(n:Int): Array[Int] = {
    Array.tabulate(n)(identity)
  }
}