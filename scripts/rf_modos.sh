# Roda os 3 modos do RF com 300 árvores em vários tamanhos: bash scripts/rf_modos.sh
echo "modo,n,tempo_ms" > resultados/rf_modos.csv
for n in 10000 20000 40000 60000 80000 100000; do
  for m in seq tree split; do
    sbt "runMain RF $m sgemm $n 300" 2>&1 | grep RESULTADO | awk -F, -v m=$m -v n=$n '{print m","n","$5}' >> resultados/rf_modos.csv
  done
done
