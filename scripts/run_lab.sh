#!/usr/bin/env bash
# Лаба 4: JMeter + Python. Нужен .tools/apache-jmeter-5.6.3/bin/jmeter
set -euo pipefail

cd "$(dirname "$0")/.."
JM=./scripts/jmeter.sh
PY=python3
PROPS=jmeter/user.properties

mkdir -p results graphs

case "${1:-help}" in

help|-h|--help)
  cat <<'EOF'
./scripts/run_lab.sh <команда>     или: ant load

  check      curl localhost:8080
  smoke      короткий load-test (10 с)
  load       warmup + config 1,2,3 по 300 с
  stress     stress-test, потоки 9..27 шаг 2 (STRESS_CONFIG=3)
  negative   ожидаем 403
  parse      все results/*.jtl
  plot       графики по .jtl + stress
  clean      очистить results/ и graphs/

Перед прогонами: SSH-туннель :8080, jmeter/user.properties, JMeter в .tools/
EOF
  ;;

check)
  test -f "$PROPS" || { echo "нет $PROPS"; exit 1; }
  ./scripts/check_server.sh 1
  ;;

smoke)
  ./scripts/check_server.sh 1
  echo ">> smoke"
  $JM -n -t jmeter/load-test.jmx -q "$PROPS" \
    -Jduration=10 -Jrampup=2 -Jthreads=2 -l results/smoke.jtl
  $PY scripts/parse_jtl.py results/smoke.jtl
  ;;

load)
  ./scripts/check_server.sh 1
  echo ">> warmup 30s"
  $JM -n -t jmeter/load-test.jmx -q "$PROPS" \
    -Jconfig=1 -Jduration=30 -Jrampup=5 -l results/warmup.jtl || true

  for cfg in 1 2 3; do
    echo ">> load config=$cfg (300s)"
    $JM -n -t jmeter/load-test.jmx -q "$PROPS" \
      -Jconfig="$cfg" -Jduration=300 \
      -l "results/load-config-${cfg}.jtl" \
      -e -o "results/load-config-${cfg}-report/"
    $PY scripts/parse_jtl.py "results/load-config-${cfg}.jtl"
    $PY scripts/plot_jtl.py "results/load-config-${cfg}.jtl" \
      -o "graphs/load-config-${cfg}" 2>/dev/null || true
  done

  echo ">> выбор config для стресса:"
  $PY scripts/pick_config.py
  ;;

stress)
  ./scripts/check_server.sh 1
  cfg="${STRESS_CONFIG:-$($PY scripts/pick_config.py 2>/dev/null || echo 1)}"
  echo ">> stress config=$cfg"

  for t in 9 11 13 15 17 19 21 23 25 27; do
    echo ">>   threads=$t (300s)"
    $JM -n -t jmeter/stress-test.jmx -q "$PROPS" \
      -Jconfig="$cfg" -Jthreads="$t" -Jrampup="$t" -Jduration=300 \
      -l "results/stress-${t}threads.jtl"
    $PY scripts/parse_jtl.py "results/stress-${t}threads.jtl"
    test "$t" = 27 || sleep 30
  done
  $PY scripts/plot_stress.py
  ;;

negative|403)
  ./scripts/check_server.sh 1
  echo ">> negative 403"
  $JM -n -t jmeter/negative-403.jmx -q "$PROPS" -l results/negative-403.jtl
  $PY scripts/parse_jtl.py results/negative-403.jtl
  ;;

parse)
  shopt -s nullglob
  files=(results/*.jtl)
  test "${#files[@]}" -gt 0 || { echo "нет .jtl в results/"; exit 1; }
  $PY scripts/parse_jtl.py "${files[@]}"
  ;;

plot)
  shopt -s nullglob
  for f in results/*.jtl; do
    $PY scripts/plot_jtl.py "$f" -o "graphs/$(basename "${f%.jtl}")" || true
  done
  test -f results/stress-9threads-metrics.json 2>/dev/null && $PY scripts/plot_stress.py || true
  ;;

clean)
  rm -rf results/*.jtl results/*.json results/*-report graphs/*.png jmeter.log 2>/dev/null || true
  mkdir -p results graphs
  echo ">> clean ok"
  ;;

*)
  echo "неизвестно: $1  (./scripts/run_lab.sh help)" >&2
  exit 1
  ;;

esac
