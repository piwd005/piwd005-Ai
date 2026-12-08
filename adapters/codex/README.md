# codex adapter

Run `python3 adapters/install.py --project /absolute/project --client codex` from the
kit root for preview. Add --apply after reviewing it. Read [installation and rollback](../../docs/INSTALLATION.md)
for the shared-directory conflict rule and actual-client discovery protocol.
The adapter copies the canonical source. It registers no MCP tools and grants no permissions.
For global workstation installation (all 59 skills, compact `AGENTS.md`, and `~/.codex/mcp_servers.piwd005.toml` MCP config snippet), run `./install.sh --with-rules` from the repository root.
Status is CREATED for copied files. Live discovery and functional verification remain NOT_RUN.
