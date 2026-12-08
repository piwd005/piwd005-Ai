#!/usr/bin/env bash
# ==============================================================================
# Private-Ai AI Developer Suite - 1-Click Complete Installer
# Installs all skills, rules, odoo-dev plugin, MCP tools, and CLI to any machine
# ==============================================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=========================================================="
echo "🚀 Installing Private-Ai Developer Suite & AI Engineering Kit"
echo "=========================================================="

# 1. Check Python 3
if ! command -v python3 &>/dev/null; then
    echo "❌ Error: python3 is not installed. Please install python3 first."
    exit 1
fi
echo "✓ Python 3 detected: $(python3 --version)"

# 2. Install Required Python Libraries into an isolated venv (fallback to --user if venv unavailable)
echo ""
echo "📦 Step 1: Installing Python Libraries (Odoo RPC, MCP, Document Readers, Linters)..."
VENV_DIR="$HOME/.local/share/piwd005-ai/venv"
VENV_PY="$VENV_DIR/bin/python3"
if python3 -m venv "$VENV_DIR" 2>/dev/null; then
    "$VENV_PY" -m pip install --upgrade pip >/dev/null 2>&1 || true
    "$VENV_PY" -m pip install \
        pylint-odoo \
        odoorpc \
        mcp \
        pandas \
        "openpyxl>=3.1.5" \
        python-docx \
        pypdf \
        Pillow \
        pytest \
        coverage \
        playwright \
        psycopg2-binary
else
    VENV_PY="$(command -v python3)"
    "$VENV_PY" -m pip install --user \
        pylint-odoo \
        odoorpc \
        mcp \
        pandas \
        "openpyxl>=3.1.5" \
        python-docx \
        pypdf \
        Pillow \
        pytest \
        coverage \
        playwright \
        psycopg2-binary || \
    "$VENV_PY" -m pip install --user --break-system-packages \
        pylint-odoo \
        odoorpc \
        mcp \
        pandas \
        "openpyxl>=3.1.5" \
        python-docx \
        pypdf \
        Pillow \
        pytest \
        coverage \
        playwright \
        psycopg2-binary
fi

echo "✓ Python libraries installed successfully ($VENV_PY)."

# Install Playwright browser binary
echo "🌐 Installing Playwright Chromium browser binary for visual verification..."
"$VENV_PY" -m playwright install chromium 2>/dev/null || true
echo "✓ Chromium browser ready."

# 3. Create Target Directories
echo ""
echo "📁 Step 2: Preparing Target Directories..."
mkdir -p "$HOME/.gemini/config/skills"
mkdir -p "$HOME/.gemini/config/plugins/odoo-dev"
mkdir -p "$HOME/.gemini/config/plugins/super-dev"
mkdir -p "$HOME/.gemini/antigravity/mcp/odoo-dev"
mkdir -p "$HOME/.gemini/antigravity/mcp/odoo-dev_odoo-dev"
mkdir -p "$HOME/.local/bin"

# 4. Copy Skills (Global)
echo "📂 Step 3: Installing All Global Skills (Universal Suite + Primacy Engineering Kit)..."
cp -r "$SCRIPT_DIR/skills/"* "$HOME/.gemini/config/skills/"
echo "✓ Skills installed in ~/.gemini/config/skills/"

# 5. Copy Plugins (odoo-dev and super-dev)
echo "🔌 Step 4: Installing Plugins & MCP Servers..."
cp -r "$SCRIPT_DIR/plugins/odoo-dev/"* "$HOME/.gemini/config/plugins/odoo-dev/"
chmod +x "$HOME/.gemini/config/plugins/odoo-dev/mcp_server.py"
cp -r "$SCRIPT_DIR/plugins/super-dev/"* "$HOME/.gemini/config/plugins/super-dev/"
chmod +x "$HOME/.gemini/config/plugins/super-dev/mcp_server.py"
echo "✓ Plugins installed in ~/.gemini/config/plugins/"

# 6. Configure Global MCP Servers (odoo-dev + super-dev)
echo "⚙️ Step 5: Registering MCP Servers in ~/.gemini/config/mcp_config.json..."
"$VENV_PY" -c "
import json, os, shutil, sys, time

cfg_path = os.path.expanduser('~/.gemini/config/mcp_config.json')
os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
data = {}
if os.path.exists(cfg_path):
    shutil.copy2(cfg_path, f'{cfg_path}.bak.{int(time.time())}')
    try:
        with open(cfg_path, 'r', encoding='utf-8') as f:
            raw = f.read().strip()
            data = json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:
        print(f'❌ Error: Existing {cfg_path} contains invalid JSON ({exc}). Aborting merge to avoid data loss.', file=sys.stderr)
        sys.exit(1)
servers = data.setdefault('mcpServers', {})
py_exec = sys.executable
servers['odoo-dev'] = {
    'command': py_exec,
    'args': [os.path.expanduser('~/.gemini/config/plugins/odoo-dev/mcp_server.py')]
}
servers['super-dev'] = {
    'command': py_exec,
    'args': [os.path.expanduser('~/.gemini/config/plugins/super-dev/mcp_server.py')]
}
with open(cfg_path, 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2)
"
echo "✓ Global MCP servers (odoo-dev + super-dev) registered."

# 7. Install CLI tools
echo "🛠 Step 6: Installing super-dev & odoo-dev CLI Utilities to ~/.local/bin/..."
cp "$SCRIPT_DIR/bin/super-dev" "$HOME/.local/bin/super-dev"
chmod +x "$HOME/.local/bin/super-dev"
cp "$SCRIPT_DIR/bin/odoo-dev" "$HOME/.local/bin/odoo-dev"
chmod +x "$HOME/.local/bin/odoo-dev"

# Ensure ~/.local/bin is in PATH in ~/.bashrc and ~/.zshrc if exists
for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
    if [ -f "$rc" ]; then
        if ! grep -q 'export PATH="$HOME/.local/bin:$PATH"' "$rc" 2>/dev/null; then
            echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$rc"
        fi
    fi
done
echo "✓ CLI tools installed at ~/.local/bin/"

# 8. Dump MCP tool schemas (odoo-dev + super-dev)
echo "📋 Step 7: Generating MCP Tool Schemas..."
"$VENV_PY" -c "
import asyncio, importlib.util, json, os

def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

async def dump_schemas():
    targets = [
        (os.path.expanduser('~/.gemini/config/plugins/odoo-dev/mcp_server.py'), [
            os.path.expanduser('~/.gemini/antigravity/mcp/odoo-dev'),
            os.path.expanduser('~/.gemini/antigravity/mcp/odoo-dev_odoo-dev'),
        ]),
        (os.path.expanduser('~/.gemini/config/plugins/super-dev/mcp_server.py'), [
            os.path.expanduser('~/.gemini/antigravity/mcp/super-dev'),
        ]),
    ]
    for srv_path, dirs in targets:
        mod = load_mod('mcp_srv', srv_path)
        tools = await mod.server.list_tools()
        for d in dirs:
            os.makedirs(d, exist_ok=True)
            for tool in tools:
                t_dict = {'name': tool.name, 'description': tool.description, 'parameters': tool.input_schema}
                with open(os.path.join(d, f'{tool.name}.json'), 'w') as f:
                    json.dump(t_dict, f, indent=2)

try:
    asyncio.run(dump_schemas())
    print('✓ Live schemas dynamically generated for odoo-dev & super-dev.')
except Exception as e:
    print(f'Notice: dynamic schema generation skipped ({e}), deploying pre-packaged schemas...')
"

# Copy pre-packaged schemas as fallback/assurance
if [ -d "$SCRIPT_DIR/mcp-schemas" ]; then
    cp -r "$SCRIPT_DIR/mcp-schemas/"*.json "$HOME/.gemini/antigravity/mcp/odoo-dev/" 2>/dev/null || true
    cp -r "$SCRIPT_DIR/mcp-schemas/"*.json "$HOME/.gemini/antigravity/mcp/odoo-dev_odoo-dev/" 2>/dev/null || true
fi
echo "✓ MCP tool schemas ready."

# 9. Install Global Directives & Rules (Antigravity / Gemini + Codex + Claude Code)
echo "📜 Step 8: Installing Global AI Directives & Rules..."
cp "$SCRIPT_DIR/AGENTS.md" "$HOME/.gemini/config/AGENTS.md"
cp "$SCRIPT_DIR/GEMINI.md" "$HOME/.gemini/GEMINI.md"
mkdir -p "$HOME/.gemini/config/plugins/odoo-dev/rules"
cp "$SCRIPT_DIR/AGENTS.md" "$HOME/.gemini/config/plugins/odoo-dev/rules/AGENTS.md"

# Multi-client parity: Codex (~/.codex + ~/.agents/skills) and Claude Code (~/.claude)
mkdir -p "$HOME/.agents/skills" "$HOME/.codex" "$HOME/.claude/skills"
cp -r "$SCRIPT_DIR/skills/"* "$HOME/.agents/skills/"
cp "$SCRIPT_DIR/AGENTS.md" "$HOME/.codex/AGENTS.md"
cp -r "$SCRIPT_DIR/skills/"* "$HOME/.claude/skills/"
cp "$SCRIPT_DIR/AGENTS.md" "$HOME/.claude/CLAUDE.md"

echo "✓ Global rules and directives installed across Antigravity, Codex, and Claude Code."

echo ""
echo "=========================================================="
echo "🎉 SUCCESS: Private-Ai Suite is completely installed!"
echo "=========================================================="
echo "To verify:"
echo "  odoo-dev doctor && super-dev doctor"
echo ""
echo "Restart your AI assistant session to activate all skills globally."
