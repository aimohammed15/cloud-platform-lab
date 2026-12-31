# Build stage: has pip and build tools, none of which ship.
FROM python:3.15-slim AS build
WORKDIR /build
RUN python -m venv /venv

# Dependencies first, so changing our code doesn't reinstall them. Hashes stop a tampered package.
COPY requirements.lock .
RUN /venv/bin/pip install --no-cache-dir --require-hashes -r requirements.lock

COPY pyproject.toml README.md ./
COPY src ./src
RUN /venv/bin/pip install --no-cache-dir --no-deps .

# Runtime stage: Python, our code and the runbooks.
FROM python:3.15-slim
WORKDIR /app
COPY --from=build /venv /venv
COPY runbooks ./runbooks

# A numeric ID, because Kubernetes can't check runAsNonRoot against a name.
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["/venv/bin/copilot"]
CMD ["serve", "--host", "0.0.0.0", "--port", "8080"]
