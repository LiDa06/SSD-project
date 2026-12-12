ARG PYTHON_IMAGE=python:3.12.16-alpine3.23@sha256:9a7b46da82fe49a9118e0aa7e35ac3b831aa53ad4f4ebf3e16654732bc958a62
FROM ${PYTHON_IMAGE} AS common

RUN apk upgrade --no-cache
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

FROM common AS dependencies

COPY requirements.lock installer.lock ./
RUN python -m pip install --no-cache-dir --require-hashes -r installer.lock \
    && python -m pip install --no-cache-dir --require-hashes --only-binary=:all: \
        --no-deps --target /runtime -r requirements.lock \
    && PYTHONPATH=/runtime python -m pip check

FROM dependencies AS test

COPY requirements-test.lock ./
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: \
    --no-deps --target /test-deps -r requirements-test.lock
ENV PYTHONPATH=/runtime:/test-deps
COPY app ./app
COPY tests ./tests
COPY pytest.ini ./
CMD ["python", "-m", "pytest", "-ra"]

FROM common AS runtime

RUN python -m pip uninstall -y pip \
    && rm -rf /usr/local/lib/python3.12/ensurepip \
    && addgroup -S appuser \
    && adduser -S -G appuser -H appuser
COPY --from=dependencies /runtime /usr/local/lib/python3.12/site-packages
COPY app ./app
USER appuser

EXPOSE 8000

CMD ["sh", "-c", "python -m app.bootstrap && exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"]
