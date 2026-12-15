#!/bin/bash
set -eu
cd "$(dirname "$0")/../bridge"
export LIBGL_ALWAYS_SOFTWARE=1 ALSOFT_DRIVERS=null
exec xvfb-run -a -s "-screen 0 1280x900x24" ./gradlew --offline runClient
