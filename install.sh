#!/usr/bin/env bash
# ==============================================================================
# piwd005-Ai AI Developer Suite - Reproducible Safe Installer
# Installs skills, plugins, MCP tools, and CLI with isolated venv,
# backup-before-overwrite, atomic JSON writes, and strict schema verification.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_ROOT="$HOME/.local/share/piwd005-ai/backups/$(date +%Y%m%d_%H%M%S)"
DRY_RUN=0
WITH_RULES=0
WITH_MCP_CLIENTS=0

for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY_RUN=1 ;;
        --with-rules) WITH_RULES=1 ;;
        --with-mcp-clients) WITH_MCP_CLIENTS=1 ;;
        -h|--help)
            echo "Usage: ./install.sh [--dry-run] [--with-rules] [--with-mcp-clients]"
            echo "  --dry-run           Preview installation steps without modifying files"
            echo "  --with-rules        Also sync global rules to ~/.gemini/GEMINI.md, ~/.codex/AGENTS.md, ~/.claude/CLAUDE.md"
            echo "  --with-mcp-clients  Also safely merge odoo-dev & super-dev MCP servers into ~/.claude.json & ~/.codex/config.toml"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg" >&2
            exit 2
            ;;
    esac
done

if [ "$DRY_RUN" -eq 1 ]; then
    echo "[DRY-RUN] Previewing piwd005-Ai installation without modifying files."
fi

backup_if_exists() {
    local target="$1"
    if [ -e "$target" ] && [ ! -L "$target" ]; then
        local rel="${target#$HOME/}"
        local dest="$BACKUP_ROOT/$rel"
        mkdir -p "$(dirname "$dest")"
        cp -a "$target" "$dest"
        echo "  ↳ Backed up existing $target -> $dest"
    fi
}

echo "=========================================================="
echo "🚀 Installing piwd005-Ai Developer Suite & Engineering Kit"
echo "=========================================================="

# 1. Check Python 3
if ! command -v python3 &>/dev/null; then
    echo "❌ Error: python3 is not installed. Please install Python >= 3.10 first."
    exit 1
fi
echo "✓ Python 3 detected: $(python3 --version)"

# 2. Install Required Python Libraries into an isolated venv
echo ""
echo "📦 Step 1: Installing Python Libraries into Isolated Venv..."
VENV_DIR="$HOME/.local/share/piwd005-ai/venv"
VENV_PY="$VENV_DIR/bin/python3"

if [ "$DRY_RUN" -eq 0 ]; then
    if python3 -m venv "$VENV_DIR"; then
        "$VENV_PY" -m pip install --upgrade pip >/dev/null 2>&1 || true
        "$VENV_PY" -m pip install -r "$SCRIPT_DIR/requirements.txt"
    elif [ "${PIWD005_ALLOW_SYSTEM_PIP:-0}" = "1" ]; then
        VENV_PY="$(command -v python3)"
        "$VENV_PY" -m pip install --user -r "$SCRIPT_DIR/requirements.txt"
    else
        echo "❌ Error: Unable to create isolated venv at $VENV_DIR (install python3-venv or set PIWD005_ALLOW_SYSTEM_PIP=1)."
        exit 1
    fi
    echo "✓ Python libraries installed cleanly ($VENV_PY)."
else
    echo "[DRY-RUN] Would create/update venv at $VENV_DIR from $SCRIPT_DIR/requirements.txt"
fi

# 3. Install Playwright browser binary
echo "🌐 Step 2: Installing Playwright Chromium browser binary..."
if [ "$DRY_RUN" -eq 0 ]; then
    if "$VENV_PY" -m playwright install chromium; then
        echo "✓ Chromium browser installed cleanly."
    else
        echo "⚠ Warning: Playwright Chromium installation failed; browser tools will require manual 'playwright install chromium'."
    fi
else
    echo "[DRY-RUN] Would run: $VENV_PY -m playwright install chromium"
fi

# 4. Prepare Directories
echo ""
echo "📁 Step 3: Preparing Target Directories..."
if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$HOME/.gemini/config/skills"
    mkdir -p "$HOME/.gemini/config/plugins/odoo-dev"
    mkdir -p "$HOME/.gemini/config/plugins/super-dev"
    mkdir -p "$HOME/.gemini/antigravity/mcp/odoo-dev"
    mkdir -p "$HOME/.gemini/antigravity/mcp/odoo-dev_odoo-dev"
    mkdir -p "$HOME/.gemini/antigravity/mcp/super-dev"
    mkdir -p "$HOME/.agents/skills" "$HOME/.codex" "$HOME/.claude/skills"
    mkdir -p "$HOME/.local/bin"
else
    echo "[DRY-RUN] Would ensure ~/.gemini, ~/.agents/skills, ~/.claude/skills, and ~/.local/bin directories"
fi

# 5. Copy Skills (with backup across Gemini, Codex/Agents, and Claude dirs)
echo "📂 Step 4: Installing Global Skills (backing up existing targets if present)..."
if [ "$DRY_RUN" -eq 0 ]; then
    SKILL_MANIFEST="$HOME/.local/share/piwd005-ai/installed_skills.txt"
    mkdir -p "$(dirname "$SKILL_MANIFEST")"
    if [ -f "$SKILL_MANIFEST" ]; then
        while IFS= read -r prev_skill; do
            [ -n "$prev_skill" ] || continue
            if [ ! -d "$SCRIPT_DIR/skills/$prev_skill" ]; then
                for base_dir in "$HOME/.gemini/config/skills" "$HOME/.agents/skills" "$HOME/.claude/skills"; do
                    if [ -d "$base_dir/$prev_skill" ]; then
                        backup_if_exists "$base_dir/$prev_skill"
                        rm -rf "$base_dir/$prev_skill"
                        echo "  ↳ Pruned removed skill: $base_dir/$prev_skill"
                    fi
                done
            fi
        done < "$SKILL_MANIFEST"
    fi
    : > "$SKILL_MANIFEST.tmp"
    for skill_dir in "$SCRIPT_DIR/skills/"*; do
        [ -d "$skill_dir" ] || continue
        sname="$(basename "$skill_dir")"
        echo "$sname" >> "$SKILL_MANIFEST.tmp"
        backup_if_exists "$HOME/.gemini/config/skills/$sname"
        backup_if_exists "$HOME/.agents/skills/$sname"
        backup_if_exists "$HOME/.claude/skills/$sname"
        cp -r "$skill_dir" "$HOME/.gemini/config/skills/"
        cp -r "$skill_dir" "$HOME/.agents/skills/"
        cp -r "$skill_dir" "$HOME/.claude/skills/"
    done
    mv "$SKILL_MANIFEST.tmp" "$SKILL_MANIFEST"
    echo "✓ Skills installed in ~/.gemini/config/skills/, ~/.agents/skills/, and ~/.claude/skills/"
else
    skill_count=$(find "$SCRIPT_DIR/skills" -maxdepth 1 -mindepth 1 -type d | wc -l)
    echo "[DRY-RUN] Would back up, prune removed managed skills, and sync $skill_count skills to ~/.gemini, ~/.agents, and ~/.claude"
fi

# 6. Copy Plugins (odoo-dev and super-dev)
echo "🔌 Step 5: Installing Plugins & MCP Servers..."
if [ "$DRY_RUN" -eq 0 ]; then
    backup_if_exists "$HOME/.gemini/config/plugins/odoo-dev"
    backup_if_exists "$HOME/.gemini/config/plugins/super-dev"
    cp -r "$SCRIPT_DIR/plugins/odoo-dev/"* "$HOME/.gemini/config/plugins/odoo-dev/"
    chmod +x "$HOME/.gemini/config/plugins/odoo-dev/mcp_server.py"
    cp -r "$SCRIPT_DIR/plugins/super-dev/"* "$HOME/.gemini/config/plugins/super-dev/"
    chmod +x "$HOME/.gemini/config/plugins/super-dev/mcp_server.py"
    echo "✓ Plugins installed in ~/.gemini/config/plugins/"
else
    echo "[DRY-RUN] Would back up and copy plugins/odoo-dev and plugins/super-dev"
fi

# 7. Configure Global MCP Servers atomically
echo "⚙️ Step 6: Registering MCP Servers atomically in ~/.gemini/config/mcp_config.json..."
if [ "$DRY_RUN" -eq 0 ]; then
"$VENV_PY" -c "
import json, os, shutil, sys, tempfile, time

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
        print(f'❌ Error: Existing {cfg_path} contains invalid JSON ({exc}). Aborting merge.', file=sys.stderr)
        sys.exit(1)
if not isinstance(data, dict):
    print(f'❌ Error: Existing {cfg_path} root is not a JSON object. Aborting.', file=sys.stderr)
    sys.exit(1)

servers = data.setdefault('mcpServers', {})
py_exec = sys.executable
for name, srv_rel in (
    ('odoo-dev', '~/.gemini/config/plugins/odoo-dev/mcp_server.py'),
    ('super-dev', '~/.gemini/config/plugins/super-dev/mcp_server.py'),
):
    existing = servers.get(name) if isinstance(servers.get(name), dict) else {}
    updated = dict(existing)
    updated['command'] = py_exec
    updated['args'] = [os.path.expanduser(srv_rel)]
    servers[name] = updated

payload = json.dumps(data, indent=2) + '\n'
json.loads(payload)
fd, tmp_path = tempfile.mkstemp(prefix='.mcp_cfg_', dir=os.path.dirname(cfg_path))
try:
    with os.fdopen(fd, 'w', encoding='utf-8') as tf:
        tf.write(payload)
        tf.flush()
        os.fsync(tf.fileno())
    os.replace(tmp_path, cfg_path)
except Exception:
    if os.path.exists(tmp_path):
        os.unlink(tmp_path)
    raise
"
echo "✓ Global MCP servers (odoo-dev + super-dev) atomically registered."
else
    echo "[DRY-RUN] Would back up and atomically update ~/.gemini/config/mcp_config.json"
fi

# 8. Install CLI tools
echo "🛠 Step 7: Installing super-dev & odoo-dev CLI Utilities to ~/.local/bin/..."
if [ "$DRY_RUN" -eq 0 ]; then
    backup_if_exists "$HOME/.local/bin/super-dev"
    backup_if_exists "$HOME/.local/bin/odoo-dev"
    cp "$SCRIPT_DIR/bin/super-dev" "$HOME/.local/bin/super-dev"
    chmod +x "$HOME/.local/bin/super-dev"
    cp "$SCRIPT_DIR/bin/odoo-dev" "$HOME/.local/bin/odoo-dev"
    chmod +x "$HOME/.local/bin/odoo-dev"

    for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
        if [ -f "$rc" ]; then
            if ! grep -q 'export PATH="$HOME/.local/bin:$PATH"' "$rc" 2>/dev/null; then
                echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$rc"
            fi
        fi
    done
    echo "✓ CLI tools installed at ~/.local/bin/"
else
    echo "[DRY-RUN] Would install bin/super-dev and bin/odoo-dev to ~/.local/bin/"
fi

# 9. Verify & Dump Live MCP Tool Schemas (fail loudly if servers cannot import)
echo "📋 Step 8: Verifying MCP Servers & Generating Live Tool Schemas..."
if [ "$DRY_RUN" -eq 0 ]; then
"$VENV_PY" -c "
import asyncio, importlib.util, json, os, sys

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
        ], 16),
        (os.path.expanduser('~/.gemini/config/plugins/super-dev/mcp_server.py'), [
            os.path.expanduser('~/.gemini/antigravity/mcp/super-dev'),
        ], 17),
    ]
    for srv_path, dirs, min_count in targets:
        mod = load_mod('mcp_srv', srv_path)
        tools = await mod.server.list_tools()
        if len(tools) < min_count:
            raise RuntimeError(f'{srv_path} registered {len(tools)} tools (expected >= {min_count})')
        for d in dirs:
            os.makedirs(d, exist_ok=True)
            for tool in tools:
                t_dict = {'name': tool.name, 'description': tool.description, 'parameters': tool.input_schema}
                with open(os.path.join(d, f'{tool.name}.json'), 'w', encoding='utf-8') as f:
                    json.dump(t_dict, f, indent=2)

asyncio.run(dump_schemas())
print('✓ Both MCP servers imported cleanly and live schemas were generated (16 odoo-dev + 17 super-dev).')
"
else
    echo "[DRY-RUN] Would import both MCP servers in venv and generate live schemas"
fi

# 10. Install Plugin Rules, Deep Reference Doc, Client MCP Templates & Optional Global Rules (--with-rules)
echo "📜 Step 9: Installing Rules, Deep Reference & Client MCP Templates..."
if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$HOME/.local/share/piwd005-ai/docs" "$HOME/.gemini/config/docs"
    cp "$SCRIPT_DIR/docs/PRINCIPAL_ENGINEERING_LAWS.md" "$HOME/.local/share/piwd005-ai/docs/PRINCIPAL_ENGINEERING_LAWS.md"
    cp "$SCRIPT_DIR/docs/PRINCIPAL_ENGINEERING_LAWS.md" "$HOME/.gemini/config/docs/PRINCIPAL_ENGINEERING_LAWS.md"

    backup_if_exists "$HOME/.gemini/config/AGENTS.md"
    cp "$SCRIPT_DIR/AGENTS.md" "$HOME/.gemini/config/AGENTS.md"
    mkdir -p "$HOME/.gemini/config/plugins/odoo-dev/rules"
    cp "$SCRIPT_DIR/AGENTS.md" "$HOME/.gemini/config/plugins/odoo-dev/rules/AGENTS.md"

    # Write portable Codex MCP config snippet (non-destructive; Claude Code uses ~/.claude.json via --with-mcp-clients)
    "$VENV_PY" -c "
import json, os, sys, tempfile

py_exec = sys.executable
odoo_srv = os.path.expanduser('~/.gemini/config/plugins/odoo-dev/mcp_server.py')
super_srv = os.path.expanduser('~/.gemini/config/plugins/super-dev/mcp_server.py')

codex_mcp = os.path.expanduser('~/.codex/mcp_servers.piwd005.toml')
os.makedirs(os.path.dirname(codex_mcp), exist_ok=True)
toml_body = (
    '# Copy or include these tables in ~/.codex/config.toml (or pass --with-mcp-clients) to enable piwd005-Ai MCP tools in Codex\n'
    '[mcp_servers.odoo-dev]\n'
    f'command = {json.dumps(py_exec)}\n'
    f'args = [{json.dumps(odoo_srv)}]\n\n'
    '[mcp_servers.super-dev]\n'
    f'command = {json.dumps(py_exec)}\n'
    f'args = [{json.dumps(super_srv)}]\n'
)
fd2, tmp2 = tempfile.mkstemp(prefix='.codex_mcp_', dir=os.path.dirname(codex_mcp))
with os.fdopen(fd2, 'w', encoding='utf-8') as f:
    f.write(toml_body)
os.replace(tmp2, codex_mcp)
"
    echo "✓ Installed deep laws doc + Codex MCP snippet (~/.codex/mcp_servers.piwd005.toml)."

    if [ "$WITH_MCP_CLIENTS" -eq 1 ]; then
        backup_if_exists "$HOME/.claude.json"
        backup_if_exists "$HOME/.codex/config.toml"
        "$VENV_PY" -c "
import json, os, re, sys, tempfile

py_exec = sys.executable
odoo_srv = os.path.expanduser('~/.gemini/config/plugins/odoo-dev/mcp_server.py')
super_srv = os.path.expanduser('~/.gemini/config/plugins/super-dev/mcp_server.py')

# 1. Atomic merge into ~/.claude.json
claude_cfg = os.path.expanduser('~/.claude.json')
data = {}
if os.path.exists(claude_cfg):
    with open(claude_cfg, 'r', encoding='utf-8') as f:
        raw = f.read().strip()
        data = json.loads(raw) if raw else {}
if not isinstance(data, dict):
    raise SystemExit(f'Existing {claude_cfg} root is not a JSON object')
mcps = data.setdefault('mcpServers', {})
mcps['odoo-dev'] = {'command': py_exec, 'args': [odoo_srv]}
mcps['super-dev'] = {'command': py_exec, 'args': [super_srv]}
payload = json.dumps(data, indent=2) + '\n'
json.loads(payload)
fd, tmp = tempfile.mkstemp(prefix='.claude_json_', dir=os.path.dirname(claude_cfg))
with os.fdopen(fd, 'w', encoding='utf-8') as f:
    f.write(payload)
    f.flush()
    os.fsync(f.fileno())
os.replace(tmp, claude_cfg)

# 2. Managed block update in ~/.codex/config.toml
codex_cfg = os.path.expanduser('~/.codex/config.toml')
os.makedirs(os.path.dirname(codex_cfg), exist_ok=True)
existing_toml = ''
if os.path.exists(codex_cfg):
    with open(codex_cfg, 'r', encoding='utf-8') as f:
        existing_toml = f.read()
marker_re = re.compile(r'\n?# BEGIN PIWD005-AI MCP\n.*?# END PIWD005-AI MCP\n?', re.DOTALL)
cleaned = marker_re.sub('\n', existing_toml).rstrip()
block = (
    '# BEGIN PIWD005-AI MCP\n'
    '[mcp_servers.odoo-dev]\n'
    f'command = {json.dumps(py_exec)}\n'
    f'args = [{json.dumps(odoo_srv)}]\n\n'
    '[mcp_servers.super-dev]\n'
    f'command = {json.dumps(py_exec)}\n'
    f'args = [{json.dumps(super_srv)}]\n'
    '# END PIWD005-AI MCP\n'
)
if '[mcp_servers.odoo-dev]' in cleaned or '[mcp_servers.super-dev]' in cleaned:
    new_toml = cleaned + '\n'
    print('ℹ Preserved existing unmanaged [mcp_servers.*] entries in ~/.codex/config.toml.')
else:
    new_toml = (cleaned + '\n\n' + block) if cleaned else block
fd2, tmp2 = tempfile.mkstemp(prefix='.codex_toml_', dir=os.path.dirname(codex_cfg))
with os.fdopen(fd2, 'w', encoding='utf-8') as f:
    f.write(new_toml)
    f.flush()
    os.fsync(f.fileno())
os.replace(tmp2, codex_cfg)
"
        echo "✓ Registered MCP servers atomically for Claude Code (~/.claude.json) and Codex (~/.codex/config.toml)."
    fi

    if [ "$WITH_RULES" -eq 1 ]; then
        backup_if_exists "$HOME/.gemini/GEMINI.md"
        backup_if_exists "$HOME/.gemini/config/GEMINI.md"
        backup_if_exists "$HOME/.codex/AGENTS.md"
        backup_if_exists "$HOME/.claude/CLAUDE.md"
        cp "$SCRIPT_DIR/GEMINI.md" "$HOME/.gemini/GEMINI.md"
        cp "$SCRIPT_DIR/GEMINI.md" "$HOME/.gemini/config/GEMINI.md"
        cp "$SCRIPT_DIR/AGENTS.md" "$HOME/.codex/AGENTS.md"
        cp "$SCRIPT_DIR/AGENTS.md" "$HOME/.claude/CLAUDE.md"
        echo "✓ Global rules updated across Antigravity (~/.gemini/), Codex (~/.codex/AGENTS.md), and Claude (~/.claude/CLAUDE.md)."
    else
        echo "ℹ Skipped overwriting ~/.gemini/GEMINI.md, ~/.gemini/config/GEMINI.md, ~/.codex/AGENTS.md, and ~/.claude/CLAUDE.md (pass --with-rules to update global client directives)."
    fi
else
    echo "[DRY-RUN] Would install deep laws doc, plugin rules, client MCP templates (and global rules/MCP clients if flagged)"
fi

echo ""
echo "=========================================================="
if [ "$DRY_RUN" -eq 1 ]; then
    echo "🎉 DRY-RUN COMPLETE: No files were modified."
else
    echo "🎉 SUCCESS: piwd005-Ai Developer Suite installed and verified!"
    echo "Backups (if any pre-existing files existed): $BACKUP_ROOT"
fi
echo "=========================================================="
echo "To verify:"
echo "  odoo-dev doctor && super-dev doctor"
