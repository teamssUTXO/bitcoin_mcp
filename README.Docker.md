# Docker

### Build and run

```bash
docker compose up --build
```

The MCP endpoint is http://localhost:3000/mcp and http://localhost:3000/health answers `{"status": "healthy"}`.

`compose.yaml` publishes the port on `127.0.0.1` only, so the server is reachable from this machine and not from your network.

### Exposing the server

Before you remove `127.0.0.1:` from `compose.yaml` or deploy the image elsewhere, set these variables (in your shell or in a `.env` file next to `compose.yaml`):

- `BITCOIN_MCP_AUTH_TOKEN`: clients must then send `Authorization: Bearer <token>`. Generate one with `openssl rand -hex 32`.
- `BITCOIN_MCP_ALLOWED_HOSTS`: the host name clients use, e.g. `mcp.example.com`. Other `Host` headers are refused (DNS rebinding protection).
- `BITCOIN_MCP_ALLOWED_ORIGINS`: only if a browser app calls the server, e.g. `https://app.example.com`.

Put it behind HTTPS (reverse proxy or tunnel): the server itself speaks plain HTTP.

### Deploying to the cloud

Build the image, e.g. `docker build -t bitcoin-mcp .`. If your cloud uses a different CPU architecture than your machine (e.g. you are on an Apple Silicon Mac and the cloud is amd64), build for that platform: `docker build --platform=linux/amd64 -t bitcoin-mcp .`. Then push it to your registry, e.g. `docker push myregistry.com/bitcoin-mcp`.

See Docker's [getting started](https://docs.docker.com/go/get-started-sharing/) docs for more on building and pushing.
