# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 1.0.x   | ✅         |

---

## Reporting Security Vulnerabilities

We take the security of this project seriously. If you believe you have discovered a security vulnerability, we appreciate your help in disclosing it to us responsibly.

⚠️ **Please DO NOT create a public GitHub issue for security vulnerabilities**

**To report a security vulnerability, send a private message to the maintainers : `teamsutxo` on Discord**

### Information to Include

To help understand and resolve the vulnerability, please provide the following information:

- Description: A clear and detailed description of the vulnerability
- Steps to Reproduce: Step-by-step instructions demonstrating how to exploit the vulnerability
- Impact Assessment: Potential consequences if the vulnerability is exploited
- Affected Components: Specific parts of the codebase, versions, or configurations affected
- Suggested Fix: If you have ideas for fixing it

### Response

We will acknowledge receipt of your report within 24 hours
We aim to resolve critical vulnerabilities within 1 week

---

## Security Considerations for Users

To ensure secure API access and MCP server operations, please follow these best practices:

- Environment Isolation: Run MCP servers in isolated environments (containers, VMs, or sandboxed processes) when possible
- File Permissions: Restrict access to sensitive configuration files using `chmod 600 [CONFIG_FILE]`. 
- Network Restrictions: Limit network access to only required ports and protocols
- Log Monitoring: Regularly review server logs for suspicious activity or unauthorized access attempts
- Dependency Security: Audit the pinned dependencies for known vulnerabilities with `uvx pip-audit -r requirements.txt`

## HTTP Mode

The stdio mode used by desktop and CLI clients opens no network port. In HTTP mode (`bitcoin-mcp --port <port>`):

- The server listens on `127.0.0.1` unless `--host` / `BITCOIN_MCP_HOST` says otherwise.
- Requests whose `Host` header is not localhost or listed in `--allowed-hosts` are refused with `421` (DNS rebinding protection).
- Requests whose `Origin` is not localhost or listed in `--allowed-origins` are refused with `403`; CORS is answered only for those origins and never with credentials.
- When `BITCOIN_MCP_AUTH_TOKEN` is set, `/mcp` requires `Authorization: Bearer <token>` (compared in constant time); `/health` stays open for probes.
- There is no TLS: put the server behind an HTTPS reverse proxy or tunnel before exposing it, and set a token.
