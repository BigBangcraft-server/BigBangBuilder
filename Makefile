build/view: native/view.cpp
	mkdir -p build
	g++ -std=c++17 -O3 -fopenmp -o $@ $<
test: build/view build/voxel
	.venv/bin/python -m pytest -q
fabric:
	cd bridge && JAVA_HOME="$${BBB_JAVA21:-/usr/lib/jvm/java-21-openjdk-amd64}" ./gradlew build

.PHONY: test paper fabric studio
paper:
	JAVA_HOME="$${BBB_JAVA25:-/usr/lib/jvm/java-25-openjdk-amd64}" ./bridge/gradlew -p paper --no-daemon --max-workers=2 build
studio:
	.venv/bin/python tools/studio26.py build

.PHONY: test-contract test-integration acceptance dist
test-contract: build/view build/voxel
	.venv/bin/python tools/mcp_contract.py
test-integration:
	.venv/bin/python tools/live_contract.py local/lab21/run/bbb local/lab26/spool local/accept/CentroP03
acceptance:
	.venv/bin/python tools/acceptance.py
dist: test test-contract paper fabric studio
	.venv/bin/python tools/release.py

build/voxel: native/voxel.cpp
	mkdir -p build
	$(CXX) -std=c++17 -O3 -o $@ $<
