# The context is staged from an allowlist by tools/container.py.
FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS sdk
ARG SDK_ID
LABEL bbb.sdk=$SDK_ID
COPY bbb/sdk.py bbb/runner.py /sdk/
USER 65534:65534
ENTRYPOINT ["python","-I","-S","-B","/sdk/runner.py"]

FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS deps
COPY wheels /wheels
COPY constraints.txt requirements.txt /
RUN python -m pip install --no-cache-dir --disable-pip-version-check --ignore-installed --no-index --find-links=/wheels --target=/packages -r requirements.txt -c constraints.txt

FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS service
COPY --from=deps /packages /packages
WORKDIR /app
COPY bbb /app/bbb
COPY build /app/build
COPY examples /app/examples
ENV BBB_HEADLESS=1 PYTHONPATH=/packages BBB_HOME=/data/projects BBB_JAR=/assets/client.jar OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
USER 65534:65534
ENTRYPOINT ["python","-B","-m","bbb.server"]
