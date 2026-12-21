# syntax=docker/dockerfile:1

# Comments are provided throughout this file to help you get started.
# If you need more help, visit the Dockerfile reference guide at
# https://docs.docker.com/go/dockerfile-reference/

# Want to help us make this template better? Share your feedback here: https://forms.gle/ybq9Krt8jtBL3iCk7

ARG PYTHON_VERSION=3.12.0
FROM python:${PYTHON_VERSION}-slim as base

# Prevents Python from writing pyc files.
ENV PYTHONDONTWRITEBYTECODE=1

# Keeps Python from buffering stdout and stderr to avoid situations where
# the application crashes without emitting any logs due to buffering.
ENV PYTHONUNBUFFERED=1

WORKDIR /app

## Create a non-privileged user that the app will run under.
## Ensure write permissions are enabled for the repository folder to allow log generation, otherwise the script will not work.
## See https://docs.docker.com/go/dockerfile-user-best-practices/
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/nonexistent" \
    --shell "/sbin/nologin" \
    --no-create-home \
    --uid "${UID}" \
    appuser

# Install the pinned dependencies first, as a separate layer, to take advantage of Docker's caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install the server itself (provides the `bitcoin-mcp` command).
COPY . .
RUN pip install --no-cache-dir --no-deps .

# Logs go to /app/logs, writable by the non-privileged user.
ENV BITCOIN_MCP_LOG_DIR=/app/logs
RUN mkdir -p /app/logs && chown appuser:appuser /app/logs

# Switch to the non-privileged user to run the application.
USER appuser

# Expose the port that the application listens on.
EXPOSE 3000

# Run the server over Streamable HTTP (endpoint: /mcp). Inside the container it must listen on
# all interfaces to receive the published port; compose.yaml publishes it on 127.0.0.1 only.
CMD ["bitcoin-mcp", "--port", "3000", "--host", "0.0.0.0"]
