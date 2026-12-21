# Contributing to the Bitcoin MCP Server

First off, thank you for considering contributing to Bitcoin MCP Server!

Our goal is to build a comprehensive, community-driven Bitcoin MCP server that supports all possible Bitcoin operations.

# Table of contents
1. [Code of conduct](#code-of-conduct)
2. [How Can I contribute?](#how-can-i-contribute-)
4. [Development setup](#development-setup)
5. [Licence](#license)
6. [Thanks❤️](#thanks%EF%B8%8F)

---

## Code of conduct

This project is committed to providing a welcoming and inclusive environment for all contributors. Please be respectful, constructive, and professional in all interactions.

By participating, you agree to:

- Be respectful of differing viewpoints and experiences
- Accept constructive criticism gracefully
- Focus on what is best for the community

---

## How Can I contribute ?

There are many ways to contribute to the Bitcoin MCP Server:

### Code Contributions

- Add new tools: Expand the server's capabilities with new Bitcoin-related tools
- Bitcoin ecosystem expansion: Add support for Layer 2 protocols (Lightning Network, Liquid), Ordinals/Inscriptions, BRC-20 tokens, and other Bitcoin technologies
- Improve existing tools: Enhance performance, add features, or fix bugs
- Write tests: Help us improve code quality with unit and integration tests
- Add configuration examples: Support for ChatGPT, Gemini, and other LLM platforms

### Bug Reports & Feature Requests

- Report bugs you encounter
- Suggest new tools or features
- Propose improvements to existing functionality

---

## Development setup

### Prerequisites

- Python 3.12 or higher
- `uv` package manager (`uv sync` installs everything, including the `bitcoin-mcp` command)

### Project Structure

```
bitcoin_mcp/
├── mcp_config/
│   └── README.md                     # How to connect each AI client
├── src/
│   └── bitcoin_mcp/                  # The package (`bitcoin-mcp` command = main.py:main)
│       ├── api/                      # HTTP clients for the data providers
│       │   ├── client.py             # Base client: cache, retries, raises APIError
│       │   ├── mempool_client.py     # mempool.space
│       │   ├── blockchain_client.py  # blockchain.info (latest block, address history)
│       │   ├── coingecko_client.py   # CoinGecko (market data)
│       │   └── alternative_client.py # alternative.me (Fear & Greed)
│       ├── core/                     # Analyzers: turn API data into markdown for the LLM
│       ├── data/                     # Dataclasses parsing the API responses
│       ├── tools/                    # MCP tools; __init__.py registers them with one wrapper
│       ├── config.py                 # Settings
│       ├── log.py                    # Logging setup
│       └── main.py                   # Server entry point (stdio or --port for HTTP)
├── tests/
│   ├── unit_tests.py                 # Config, logger, API client, tool layer
│   ├── test_analyzers.py             # Analyzer outputs on recorded API responses
│   ├── record_fixtures.py            # Re-records tests/fixtures/
│   └── fixtures/
├── Dockerfile / compose.yaml
└── pyproject.toml
```

### Contribution Workflow

1. **Fork and clone**:
```bash
   git clone https://github.com/teamssUTXO/bitcoin_mcp.git
   cd bitcoin_mcp
```

2. **Create a feature branch**:
```bash
   git checkout -b feature/your-feature-name
```

3. **Make your changes**:
   - Follow the existing code style
   - Add or update documentation as needed
   - Include examples if adding new tools


4. **Test your changes**:

   - Use MCP Inspector to verify functionality: `uv run mcp dev src/bitcoin_mcp/main.py`
   - Unit tests coming soon - stay tuned!


5. **Commit your changes**:
```bash
   git commit -m "feat: add your feature description"
```
   
   Use conventional commit messages :
   - `feat:` for new features
   - `fix:` for bug fixes
   - `docs:` for documentation
   - `refactor:` for code refactoring
   - `test:` for adding tests

Check [Conventionals Commit Messages](https://gist.github.com/joshbuchea/6f47e86d2510bce28f8e7f42ae84c716).

6. **Push to your fork**:
```bash
   git push origin feature/your-feature-name
```

7. **Open a Pull Request** with:
   - Clear description of changes
   - Link to related issue (if applicable)
   - Screenshots or examples (if relevant)
   - Testing steps

Run the unit tests with `uv run --with pytest pytest` (analyzer tests replay real API responses from `tests/fixtures/`; refresh them with `uv run python tests/record_fixtures.py`), then check your tools by hand with [MCP Inspector](https://github.com/modelcontextprotocol/inspector).

### Adding a New Bitcoin Client

1. Create API client in `src/bitcoin_mcp/api/`
2. Define dataclasses in `src/bitcoin_mcp/data/`
3. Implement logic in `src/bitcoin_mcp/core/`
4. Create MCP tools in `src/bitcoin_mcp/tools/`: plain async functions returning a string, listed in the module's `TOOLS` tuple
5. Add that `TOOLS` tuple to `ALL_TOOLS` in `src/bitcoin_mcp/tools/__init__.py`
6. Update documentation

Errors: let exceptions propagate. `APIClient.get` raises `APIError` when a call fails, and the shared tool wrapper turns it into an MCP tool error the model can read. Return `None` only when there is legitimately no data.

Example: Adding Lightning Network Support
```
1. Create: src/bitcoin_mcp/api/lightning_client.py
2. Create: src/bitcoin_mcp/data/lightning_dataclasses.py
3. Create: src/bitcoin_mcp/core/lightning.py
4. Create: src/bitcoin_mcp/tools/lightning_tools.py
5. Update: src/bitcoin_mcp/tools/__init__.py (add lightning_tools.TOOLS to ALL_TOOLS)
6. Update: README.md (document new features)
```

---

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

## Thanks❤️

Thank you for contributing to the Bitcoin MCP Server!

