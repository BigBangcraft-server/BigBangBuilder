#!/usr/bin/env bash
set -eu
run="${BBB_FABRIC_RUN:-../local/lab21/run}"
cd "$(dirname "$(realpath "$0")")/../bridge"
mkdir -p -m 700 "$run/bbb"
if [[ ! -e "$run/options.txt" ]]; then
  printf 'onboardAccessibility:false\nrenderDistance:5\nsimulationDistance:5\nmaxFps:40\nparticles:2\n' >"$run/options.txt"
fi
export LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=3 ALSOFT_DRIVERS=null JAVA_HOME="${BBB_JAVA21:-/usr/lib/jvm/java-21-openjdk-amd64}"
exec xvfb-run -a -s "-screen 0 1280x900x24" ./gradlew --no-daemon -PbbbRunDir="${BBB_FABRIC_RUN:-../local/lab21/run}" runClient
