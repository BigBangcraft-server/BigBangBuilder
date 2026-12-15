#!/usr/bin/env bash
set -eu
cd "$1/server"
grep -qx "server-ip=127.0.0.1" server.properties
grep -qx "white-list=true" server.properties
exec "${BBB_JAVA25:-/usr/lib/jvm/java-25-openjdk-amd64}/bin/java" -Dbbb.dir="$PWD/../spool" -Dbbb.lab=true -XX:ActiveProcessorCount=3 -Xmx1400m -jar paper.jar nogui
