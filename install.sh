#!/usr/bin/env bash
# ==============================================================================
# piwd005-Ai AI Developer Suite - Reproducible Safe Installer
# Installs skills, plugins (super-dev, memory-dev, optional odoo-dev), MCP tools,
# and CLI with isolated venv, backup-before-overwrite, atomic JSON/TOML writes,
# managed rule blocks, and strict schema verification.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_ROOT="$HOME/.local/share/piwd005-ai/backups/$(date +%Y%m%d_%H%M%S)"
DRY_RUN=0
WITH_RULES=0
WITH_MCP_CLIENTS=0
UNINSTALL=0
PACK="web"

while [ $# -gt 0 ]; do
    case "$1" in
        --dry-run) DRY_RUN=1 ;;
        --with-rules) WITH_RULES=1 ;;
        --with-mcp-clients) WITH_MCP_CLIENTS=1 ;;
        --uninstall) UNINSTALL=1 ;;
        --pack)
            shift
            PACK="${1:-}"
            case "$PACK" in
                core|web|odoo|all) ;;
                *) echo "Invalid --pack value '$PACK' (expected core|web|odoo|all)" >&2; exit 2 ;;
            esac
            ;;
        --pack=*)
            PACK="${1#--pack=}"
            case "$PACK" in
                core|web|odoo|all) ;;
                *) echo "Invalid --pack value '$PACK' (expected core|web|odoo|all)" >&2; exit 2 ;;
            esac
            ;;
        -h|--help)
            echo "Usage: ./install.sh [--pack core|web|odoo|all] [--dry-run] [--with-rules] [--with-mcp-clients] [--uninstall]"
            echo "  --pack core|web|odoo|all  Dependency pack to install (default: web; use odoo or all for Odoo ERP)"
            echo "  --dry-run                 Preview installation steps without modifying files"
            echo "  --with-rules              Merge managed rules block into ~/.claude/CLAUDE.md, ~/.codex/AGENTS.md, and ~/.gemini/ files"
            echo "  --with-mcp-clients        Safely merge MCP servers into ~/.claude.json & ~/.codex/config.toml"
            echo "  --uninstall               Back up, restore pre-install rules, and remove piwd005-Ai managed components"
            exit 0
            ;;
        *)
            echo "Unknown option: $1" >&2
            exit 2
            ;;
    esac
    shift
done

if [ "$DRY_RUN" -eq 1 ]; then
    echo "[DRY-RUN] Previewing piwd005-Ai operation without modifying files (pack=$PACK, uninstall=$UNINSTALL)."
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

is_safe_skill_name() {
    case "$1" in
        ""|"."|".."|*/*|*[!A-Za-z0-9._-]*) return 1 ;;
        *) return 0 ;;
    esac
}

if [ "$UNINSTALL" -eq 1 ]; then
    echo "=========================================================="
    echo "🧹 Uninstalling piwd005-Ai Managed Components"
    echo "=========================================================="
    if [ "$DRY_RUN" -eq 1 ]; then
        echo "[DRY-RUN] Would back up and remove managed skills, plugins, venv, docs, MCP schemas/configs, CLI binaries, managed rule/MCP blocks, and managed PATH lines."
        exit 0
    fi
    SKILL_MANIFEST="$HOME/.local/share/piwd005-ai/installed_skills.txt"
    if [ -f "$SKILL_MANIFEST" ]; then
        while IFS= read -r sname; do
            is_safe_skill_name "$sname" || continue
            for base_dir in "$HOME/.gemini/config/skills" "$HOME/.agents/skills" "$HOME/.claude/skills"; do
                if [ -d "$base_dir/$sname" ]; then
                    backup_if_exists "$base_dir/$sname"
                    rm -rf "$base_dir/$sname"
                fi
            done
        done < "$SKILL_MANIFEST"
        rm -f "$SKILL_MANIFEST"
    fi
    for pdir in \
        "$HOME/.local/share/piwd005-ai/venv" \
        "$HOME/.local/share/piwd005-ai/docs" \
        "$HOME/.local/share/piwd005-ai/src" \
        "$HOME/.local/share/piwd005-ai/plugins" \
        "$HOME/.gemini/config/docs/PRINCIPAL_ENGINEERING_LAWS.md" \
        "$HOME/.gemini/config/plugins/odoo-dev" \
        "$HOME/.gemini/config/plugins/super-dev" \
        "$HOME/.gemini/config/plugins/memory-dev" \
        "$HOME/.gemini/antigravity/mcp/super-dev" \
        "$HOME/.gemini/antigravity/mcp/memory-dev" \
        "$HOME/.gemini/antigravity/mcp/odoo-dev" \
        "$HOME/.gemini/antigravity/mcp/odoo-dev_odoo-dev" \
        "$HOME/.codex/mcp_servers.piwd005.toml" \
        "$HOME/.local/share/piwd005-ai/packs" \
        "$HOME/.local/bin/piwd" \
        "$HOME/.local/bin/super-dev" \
        "$HOME/.local/bin/odoo-dev"; do
        if [ -e "$pdir" ]; then
            backup_if_exists "$pdir"
            rm -rf "$pdir"
        fi
    done
    rmdir "$HOME/.gemini/config/docs" 2>/dev/null || true
    for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
        if [ -f "$rc" ] && grep -q '# Added by piwd005-Ai' "$rc" 2>/dev/null; then
            backup_if_exists "$rc"
        fi
    done
    python3 - <<'PYEOF'
import fcntl, json, os, tempfile

def strip_managed_block(text: str, begin_marker: str, end_marker: str) -> str:
    lines = text.splitlines(keepends=True)
    out = []
    in_block = False
    removed = False
    for line in lines:
        s = line.strip()
        if not in_block and s == begin_marker:
            in_block = True
            removed = True
            if out and out[-1].strip() == "" and len(out) >= 2 and out[-2].strip() != "":
                out.pop()
            continue
        if in_block:
            if s == end_marker:
                in_block = False
            continue
        out.append(line)
    if not removed:
        return text
    while out and out[-1].strip() == "" and (len(out) == 1 or out[-2].strip() == ""):
        out.pop()
    return "".join(out)

for rc_rel in ("~/.bashrc", "~/.zshrc"):
    rc_path = os.path.expanduser(rc_rel)
    if os.path.isfile(rc_path):
        with open(rc_path, "r", encoding="utf-8") as rf:
            lines = rf.read().splitlines(keepends=True)
        filtered = [ln for ln in lines if "# Added by piwd005-Ai" not in ln]
        if len(filtered) != len(lines):
            fd, tmp = tempfile.mkstemp(prefix=".piwd_rc_", dir=os.path.dirname(rc_path))
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write("".join(filtered))
            os.replace(tmp, rc_path)

for path_rel in ("~/.claude/CLAUDE.md", "~/.codex/AGENTS.md"):
    p = os.path.expanduser(path_rel)
    if os.path.isfile(p):
        txt = open(p, "r", encoding="utf-8").read()
        cleaned = strip_managed_block(txt, "<!-- BEGIN PIWD005-AI RULES -->", "<!-- END PIWD005-AI RULES -->")
        fd, tmp = tempfile.mkstemp(prefix=".piwd_un_", dir=os.path.dirname(p))
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(cleaned)
        os.replace(tmp, p)

codex_cfg = os.path.expanduser("~/.codex/config.toml")
if os.path.isfile(codex_cfg):
    txt = open(codex_cfg, "r", encoding="utf-8").read()
    cleaned = strip_managed_block(txt, "# BEGIN PIWD005-AI MCP", "# END PIWD005-AI MCP")
    fd, tmp = tempfile.mkstemp(prefix=".piwd_un_", dir=os.path.dirname(codex_cfg))
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(cleaned)
    os.replace(tmp, codex_cfg)

for jpath in (os.path.expanduser("~/.gemini/config/mcp_config.json"), os.path.expanduser("~/.claude.json")):
    if os.path.isfile(jpath):
        lock_path = f"{jpath}.lock"
        with open(lock_path, "w", encoding="utf-8") as lf:
            fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
            try:
                try:
                    data = json.load(open(jpath, "r", encoding="utf-8"))
                except Exception:
                    continue
                if isinstance(data, dict) and isinstance(data.get("mcpServers"), dict):
                    for srv in ("odoo-dev", "super-dev", "memory-dev"):
                        data["mcpServers"].pop(srv, None)
                    fd, tmp = tempfile.mkstemp(prefix=".piwd_un_", dir=os.path.dirname(jpath))
                    with os.fdopen(fd, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2)
                        f.write("\n")
                    os.replace(tmp, jpath)
            finally:
                fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
        try:
            os.unlink(lock_path)
        except OSError:
            pass
PYEOF
    PRE_BACKUP_DIR="$HOME/.local/share/piwd005-ai/pre_install_backups"
    for rel_g in ".gemini/GEMINI.md" ".gemini/config/GEMINI.md" ".gemini/config/AGENTS.md"; do
        target_g="$HOME/$rel_g"
        saved_g="$PRE_BACKUP_DIR/$rel_g"
        absent_marker="$PRE_BACKUP_DIR/${rel_g}.absent"
        if [ -f "$saved_g" ]; then
            backup_if_exists "$target_g"
            mkdir -p "$(dirname "$target_g")"
            cp -a "$saved_g" "$target_g"
            rm -f "$saved_g"
            echo "  ↳ Restored pre-install $target_g"
        elif [ -f "$absent_marker" ]; then
            backup_if_exists "$target_g"
            rm -f "$target_g" "$absent_marker"
            echo "  ↳ Removed installer-created $target_g"
        fi
    done
    echo "✓ piwd005-Ai uninstalled cleanly."
    echo "  Removed: managed skills, plugins, venv, docs, MCP schemas/configs, CLI binaries, managed rule blocks, and managed PATH lines."
    echo "  Preserved intentionally: ~/.local/share/piwd005-ai/{memory.db,audit.jsonl,backups}"
    exit 0
fi

echo "=========================================================="
echo "🚀 Installing piwd005-Ai Developer Suite (pack=$PACK)"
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

install_python_deps() {
    local py_cmd="$1"
    shift
    local lock_args=()
    if [ -f "$SCRIPT_DIR/requirements.lock" ]; then
        lock_args=(-c "$SCRIPT_DIR/requirements.lock")
    fi
    if [ "$PACK" = "core" ]; then
        "$py_cmd" -m pip install "$@" "${lock_args[@]}" -r "$SCRIPT_DIR/requirements-core.txt"
    elif [ "$PACK" = "web" ]; then
        "$py_cmd" -m pip install "$@" "${lock_args[@]}" -r "$SCRIPT_DIR/requirements-core.txt" "playwright>=1.40.0,<2.0.0" "Pillow>=13.0.0,<14.0.0" "python-docx>=1.1.0,<2.0.0" "pypdf>=4.0.0,<8.0.0"
    else
        if [ -f "$SCRIPT_DIR/requirements.lock" ]; then
            "$py_cmd" -m pip install "$@" -r "$SCRIPT_DIR/requirements.lock"
        else
            "$py_cmd" -m pip install "$@" -r "$SCRIPT_DIR/requirements.txt"
        fi
    fi
}

if [ "$DRY_RUN" -eq 0 ]; then
    if python3 -m venv "$VENV_DIR"; then
        "$VENV_PY" -m pip install --upgrade pip >/dev/null 2>&1 || true
        install_python_deps "$VENV_PY"
    elif [ "${PIWD005_ALLOW_SYSTEM_PIP:-0}" = "1" ]; then
        VENV_PY="$(command -v python3)"
        install_python_deps "$VENV_PY" --user
    else
        echo "❌ Error: Unable to create isolated venv at $VENV_DIR (install python3-venv or set PIWD005_ALLOW_SYSTEM_PIP=1)."
        exit 1
    fi
    echo "✓ Python libraries installed cleanly ($VENV_PY, pack=$PACK, locked=$([ -f "$SCRIPT_DIR/requirements.lock" ] && echo yes || echo no))."
else
    echo "[DRY-RUN] Would create/update venv at $VENV_DIR (pack=$PACK, constraints=$([ -f "$SCRIPT_DIR/requirements.lock" ] && echo requirements.lock || echo requirements.txt))"
fi

# 3. Install Playwright browser binary (only for web/odoo/all packs)
echo "🌐 Step 2: Installing Playwright Chromium browser binary..."
if [ "$PACK" = "core" ]; then
    echo "ℹ Skipping Chromium download for --pack core."
elif [ "$DRY_RUN" -eq 0 ]; then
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
PLUGIN_HOME="$HOME/.local/share/piwd005-ai/plugins"
if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$HOME/.gemini/config/skills"
    mkdir -p "$PLUGIN_HOME/super-dev" "$PLUGIN_HOME/memory-dev"
    mkdir -p "$HOME/.gemini/config/plugins/super-dev" "$HOME/.gemini/config/plugins/memory-dev"
    mkdir -p "$HOME/.gemini/antigravity/mcp/super-dev" "$HOME/.gemini/antigravity/mcp/memory-dev"
    if [ "$PACK" = "odoo" ] || [ "$PACK" = "all" ]; then
        mkdir -p "$PLUGIN_HOME/odoo-dev"
        mkdir -p "$HOME/.gemini/config/plugins/odoo-dev"
        mkdir -p "$HOME/.gemini/antigravity/mcp/odoo-dev" "$HOME/.gemini/antigravity/mcp/odoo-dev_odoo-dev"
    fi
    mkdir -p "$HOME/.agents/skills" "$HOME/.codex" "$HOME/.claude/skills"
    mkdir -p "$HOME/.local/bin"
else
    echo "[DRY-RUN] Would ensure ~/.local/share/piwd005-ai/plugins, ~/.gemini, ~/.agents/skills, ~/.claude/skills, and ~/.local/bin directories"
fi

# 5. Copy Skills (with backup + clean replace + traversal-safe pruning via installed_skills.txt)
echo "📂 Step 4: Installing Global Skills (backing up existing targets if present)..."
if [ "$DRY_RUN" -eq 0 ]; then
    SKILL_MANIFEST="$HOME/.local/share/piwd005-ai/installed_skills.txt"
    mkdir -p "$(dirname "$SKILL_MANIFEST")"
    if [ -f "$SKILL_MANIFEST" ]; then
        while IFS= read -r prev_skill; do
            if ! is_safe_skill_name "$prev_skill"; then
                echo "  ⚠ Skipping unsafe skill entry in manifest: '$prev_skill'" >&2
                continue
            fi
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
        is_safe_skill_name "$sname" || continue
        echo "$sname" >> "$SKILL_MANIFEST.tmp"
        for base_dir in "$HOME/.gemini/config/skills" "$HOME/.agents/skills" "$HOME/.claude/skills"; do
            backup_if_exists "$base_dir/$sname"
            rm -rf "$base_dir/$sname"
            cp -r "$skill_dir" "$base_dir/$sname"
        done
    done
    mv "$SKILL_MANIFEST.tmp" "$SKILL_MANIFEST"
    echo "✓ Skills installed cleanly in ~/.gemini/config/skills/, ~/.agents/skills/, and ~/.claude/skills/"
else
    skill_count=$(find "$SCRIPT_DIR/skills" -maxdepth 1 -mindepth 1 -type d | wc -l)
    echo "[DRY-RUN] Would back up, cleanly replace $skill_count skills, and prune removed managed skills in ~/.gemini, ~/.agents, and ~/.claude"
fi

# 6. Copy Core Package & Plugins (canonical XDG ~/.local/share/piwd005-ai/ + Antigravity mirror)
echo "🔌 Step 5: Installing piwd005_core, Plugins & MCP Servers..."
SRC_HOME="$HOME/.local/share/piwd005-ai/src"
if [ "$DRY_RUN" -eq 0 ]; then
    backup_if_exists "$SRC_HOME/piwd005_core"
    rm -rf "$SRC_HOME/piwd005_core"
    mkdir -p "$SRC_HOME/piwd005_core"
    cp -r "$SCRIPT_DIR/src/piwd005_core/"* "$SRC_HOME/piwd005_core/"
    PACKS_HOME="$HOME/.local/share/piwd005-ai/packs"
    backup_if_exists "$PACKS_HOME"
    rm -rf "$PACKS_HOME"
    mkdir -p "$PACKS_HOME"
    cp -r "$SCRIPT_DIR/packs/"* "$PACKS_HOME/"
    for plg in super-dev memory-dev; do
        backup_if_exists "$PLUGIN_HOME/$plg"
        rm -rf "$PLUGIN_HOME/$plg"
        mkdir -p "$PLUGIN_HOME/$plg"
        cp -r "$SCRIPT_DIR/plugins/$plg/"* "$PLUGIN_HOME/$plg/"
        chmod +x "$PLUGIN_HOME/$plg/mcp_server.py"
        backup_if_exists "$HOME/.gemini/config/plugins/$plg"
        rm -rf "$HOME/.gemini/config/plugins/$plg"
        mkdir -p "$HOME/.gemini/config/plugins/$plg"
        cp -r "$SCRIPT_DIR/plugins/$plg/"* "$HOME/.gemini/config/plugins/$plg/"
        chmod +x "$HOME/.gemini/config/plugins/$plg/mcp_server.py"
    done
    if [ "$PACK" = "odoo" ] || [ "$PACK" = "all" ]; then
        backup_if_exists "$PLUGIN_HOME/odoo-dev"
        rm -rf "$PLUGIN_HOME/odoo-dev"
        mkdir -p "$PLUGIN_HOME/odoo-dev"
        cp -r "$SCRIPT_DIR/plugins/odoo-dev/"* "$PLUGIN_HOME/odoo-dev/"
        chmod +x "$PLUGIN_HOME/odoo-dev/mcp_server.py"
        backup_if_exists "$HOME/.gemini/config/plugins/odoo-dev"
        rm -rf "$HOME/.gemini/config/plugins/odoo-dev"
        mkdir -p "$HOME/.gemini/config/plugins/odoo-dev"
        cp -r "$SCRIPT_DIR/plugins/odoo-dev/"* "$HOME/.gemini/config/plugins/odoo-dev/"
        chmod +x "$HOME/.gemini/config/plugins/odoo-dev/mcp_server.py"
    fi
    echo "✓ Core package & plugins installed under ~/.local/share/piwd005-ai/ (and mirrored to ~/.gemini/config/plugins/)."
else
    echo "[DRY-RUN] Would back up and cleanly install piwd005_core and plugins (super-dev, memory-dev, plus odoo-dev for odoo/all pack)"
fi

# 7. Configure Global MCP Servers atomically
echo "⚙️ Step 6: Registering MCP Servers atomically in ~/.gemini/config/mcp_config.json..."
if [ "$DRY_RUN" -eq 0 ]; then
PIWD_PACK="$PACK" "$VENV_PY" -c "
import json, os, shutil, sys, tempfile, time

pack = os.environ.get('PIWD_PACK', 'all')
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
pairs = [
    ('super-dev', '~/.local/share/piwd005-ai/plugins/super-dev/mcp_server.py'),
    ('memory-dev', '~/.local/share/piwd005-ai/plugins/memory-dev/mcp_server.py'),
]
if pack in ('odoo', 'all'):
    pairs.insert(0, ('odoo-dev', '~/.local/share/piwd005-ai/plugins/odoo-dev/mcp_server.py'))
for name, srv_rel in pairs:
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
echo "✓ Global MCP servers atomically registered."
else
    echo "[DRY-RUN] Would back up and atomically update ~/.gemini/config/mcp_config.json"
fi

# 8. Install CLI tools
echo "🛠 Step 7: Installing piwd, super-dev & odoo-dev CLI Utilities to ~/.local/bin/..."
if [ "$DRY_RUN" -eq 0 ]; then
    backup_if_exists "$HOME/.local/bin/piwd"
    backup_if_exists "$HOME/.local/bin/super-dev"
    backup_if_exists "$HOME/.local/bin/odoo-dev"
    cp "$SCRIPT_DIR/bin/piwd" "$HOME/.local/bin/piwd"
    chmod +x "$HOME/.local/bin/piwd"
    cp "$SCRIPT_DIR/bin/super-dev" "$HOME/.local/bin/super-dev"
    chmod +x "$HOME/.local/bin/super-dev"
    cp "$SCRIPT_DIR/bin/odoo-dev" "$HOME/.local/bin/odoo-dev"
    chmod +x "$HOME/.local/bin/odoo-dev"

    for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
        if [ -f "$rc" ]; then
            if ! grep -q 'export PATH="$HOME/.local/bin:$PATH"' "$rc" 2>/dev/null; then
                backup_if_exists "$rc"
                echo 'export PATH="$HOME/.local/bin:$PATH"  # Added by piwd005-Ai' >> "$rc"
                echo "  ↳ Added ~/.local/bin to PATH in $rc"
            fi
        fi
    done
    echo "✓ CLI tools installed at ~/.local/bin/"
else
    echo "[DRY-RUN] Would install bin/piwd, bin/super-dev, and bin/odoo-dev to ~/.local/bin/ (and add PATH line to ~/.bashrc / ~/.zshrc if missing)"
fi

# 9. Verify & Dump Live MCP Tool Schemas
echo "📋 Step 8: Verifying MCP Servers & Generating Live Tool Schemas..."
if [ "$DRY_RUN" -eq 0 ]; then
PIWD_PACK="$PACK" "$VENV_PY" -c "
import asyncio, importlib.util, inspect, json, os

def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

async def dump_schemas():
    pack = os.environ.get('PIWD_PACK', 'all')
    targets = [
        (os.path.expanduser('~/.local/share/piwd005-ai/plugins/super-dev/mcp_server.py'), [
            os.path.expanduser('~/.gemini/antigravity/mcp/super-dev'),
        ], 21),
        (os.path.expanduser('~/.local/share/piwd005-ai/plugins/memory-dev/mcp_server.py'), [
            os.path.expanduser('~/.gemini/antigravity/mcp/memory-dev'),
        ], 8),
    ]
    if pack in ('odoo', 'all'):
        targets.insert(0, (os.path.expanduser('~/.local/share/piwd005-ai/plugins/odoo-dev/mcp_server.py'), [
            os.path.expanduser('~/.gemini/antigravity/mcp/odoo-dev'),
            os.path.expanduser('~/.gemini/antigravity/mcp/odoo-dev_odoo-dev'),
        ], 16))
    total = 0
    for srv_path, dirs, min_count in targets:
        mod = load_mod('mcp_srv', srv_path)
        tools = await mod.server.list_tools()
        if len(tools) < min_count:
            raise RuntimeError(f'{srv_path} registered {len(tools)} tools (expected >= {min_count})')
        total += len(tools)
        for d in dirs:
            os.makedirs(d, exist_ok=True)
            for tool in tools:
                t_dict = {'name': tool.name, 'description': inspect.cleandoc(tool.description or ''), 'parameters': tool.input_schema}
                with open(os.path.join(d, f'{tool.name}.json'), 'w', encoding='utf-8') as f:
                    json.dump(t_dict, f, indent=2)
                    f.write('\n')
    print(f'✓ Active MCP servers imported cleanly and live schemas generated ({total} tools).')

asyncio.run(dump_schemas())
"
else
    echo "[DRY-RUN] Would import active MCP servers in venv and generate live schemas"
fi

# 10. Install Plugin Rules, Deep Reference Doc, Client MCP Templates & Managed Global Rules (--with-rules)
echo "📜 Step 9: Installing Rules, Deep Reference & Client MCP Templates..."
if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$HOME/.local/share/piwd005-ai/docs" "$HOME/.gemini/config/docs"
    cp "$SCRIPT_DIR/docs/PRINCIPAL_ENGINEERING_LAWS.md" "$HOME/.local/share/piwd005-ai/docs/PRINCIPAL_ENGINEERING_LAWS.md"
    cp "$SCRIPT_DIR/docs/PRINCIPAL_ENGINEERING_LAWS.md" "$HOME/.gemini/config/docs/PRINCIPAL_ENGINEERING_LAWS.md"

    if [ "$PACK" = "odoo" ] || [ "$PACK" = "all" ]; then
        mkdir -p "$HOME/.local/share/piwd005-ai/plugins/odoo-dev/rules" "$HOME/.gemini/config/plugins/odoo-dev/rules"
        cp "$SCRIPT_DIR/AGENTS.md" "$HOME/.local/share/piwd005-ai/plugins/odoo-dev/rules/AGENTS.md"
        cp "$SCRIPT_DIR/AGENTS.md" "$HOME/.gemini/config/plugins/odoo-dev/rules/AGENTS.md"
    fi

    PIWD_PACK="$PACK" "$VENV_PY" -c "
import json, os, sys, tempfile

py_exec = sys.executable
pack = os.environ.get('PIWD_PACK', 'web')
super_srv = os.path.expanduser('~/.local/share/piwd005-ai/plugins/super-dev/mcp_server.py')
mem_srv = os.path.expanduser('~/.local/share/piwd005-ai/plugins/memory-dev/mcp_server.py')
odoo_srv = os.path.expanduser('~/.local/share/piwd005-ai/plugins/odoo-dev/mcp_server.py')

codex_mcp = os.path.expanduser('~/.codex/mcp_servers.piwd005.toml')
os.makedirs(os.path.dirname(codex_mcp), exist_ok=True)
lines = [
    '# Copy or include these tables in ~/.codex/config.toml (or pass --with-mcp-clients) to enable piwd005-Ai MCP tools in Codex',
]
if pack in ('odoo', 'all'):
    lines += ['[mcp_servers.odoo-dev]', f'command = {json.dumps(py_exec)}', f'args = [{json.dumps(odoo_srv)}]', '']
lines += [
    '[mcp_servers.super-dev]', f'command = {json.dumps(py_exec)}', f'args = [{json.dumps(super_srv)}]', '',
    '[mcp_servers.memory-dev]', f'command = {json.dumps(py_exec)}', f'args = [{json.dumps(mem_srv)}]', '',
]
fd2, tmp2 = tempfile.mkstemp(prefix='.codex_mcp_', dir=os.path.dirname(codex_mcp))
with os.fdopen(fd2, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
os.replace(tmp2, codex_mcp)
"
    echo "✓ Installed deep laws doc + Codex MCP snippet (~/.codex/mcp_servers.piwd005.toml)."

    if [ "$WITH_MCP_CLIENTS" -eq 1 ]; then
        if command -v pgrep >/dev/null 2>&1 && pgrep -x claude >/dev/null 2>&1; then
            echo "⚠ Warning: 'claude' process appears to be running; close Claude Code before editing ~/.claude.json if you see lost settings."
        fi
        backup_if_exists "$HOME/.claude.json"
        backup_if_exists "$HOME/.codex/config.toml"
        PIWD_PACK="$PACK" "$VENV_PY" -c "
import fcntl, json, os, re, sys, tempfile

pack = os.environ.get('PIWD_PACK', 'web')
py_exec = sys.executable
super_srv = os.path.expanduser('~/.local/share/piwd005-ai/plugins/super-dev/mcp_server.py')
mem_srv = os.path.expanduser('~/.local/share/piwd005-ai/plugins/memory-dev/mcp_server.py')
odoo_srv = os.path.expanduser('~/.local/share/piwd005-ai/plugins/odoo-dev/mcp_server.py')

claude_cfg = os.path.expanduser('~/.claude.json')
lock_path = f'{claude_cfg}.lock'
with open(lock_path, 'w', encoding='utf-8') as lf:
    fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
    try:
        data = {}
        if os.path.exists(claude_cfg):
            with open(claude_cfg, 'r', encoding='utf-8') as f:
                raw = f.read().strip()
                data = json.loads(raw) if raw else {}
        if not isinstance(data, dict):
            raise SystemExit(f'Existing {claude_cfg} root is not a JSON object')
        mcps = data.setdefault('mcpServers', {})
        if pack in ('odoo', 'all'):
            mcps['odoo-dev'] = {'command': py_exec, 'args': [odoo_srv]}
        mcps['super-dev'] = {'command': py_exec, 'args': [super_srv]}
        mcps['memory-dev'] = {'command': py_exec, 'args': [mem_srv]}
        payload = json.dumps(data, indent=2) + '\n'
        json.loads(payload)
        fd, tmp = tempfile.mkstemp(prefix='.claude_json_', dir=os.path.dirname(claude_cfg))
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, claude_cfg)
    finally:
        fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
try:
    os.unlink(lock_path)
except OSError:
    pass

def _strip_block(text, begin_m, end_m):
    lines = text.splitlines(keepends=True)
    out, in_blk, removed = [], False, False
    for ln in lines:
        s = ln.strip()
        if not in_blk and s == begin_m:
            in_blk, removed = True, True
            if out and out[-1].strip() == '' and len(out) >= 2 and out[-2].strip() != '':
                out.pop()
            continue
        if in_blk:
            if s == end_m:
                in_blk = False
            continue
        out.append(ln)
    if not removed:
        return text
    while out and out[-1].strip() == '' and (len(out) == 1 or out[-2].strip() == ''):
        out.pop()
    return ''.join(out)

codex_cfg = os.path.expanduser('~/.codex/config.toml')
os.makedirs(os.path.dirname(codex_cfg), exist_ok=True)
existing_toml = ''
if os.path.exists(codex_cfg):
    with open(codex_cfg, 'r', encoding='utf-8') as f:
        existing_toml = f.read()
cleaned = _strip_block(existing_toml, '# BEGIN PIWD005-AI MCP', '# END PIWD005-AI MCP')
block_lines = ['# BEGIN PIWD005-AI MCP']
if pack in ('odoo', 'all'):
    block_lines += ['[mcp_servers.odoo-dev]', f'command = {json.dumps(py_exec)}', f'args = [{json.dumps(odoo_srv)}]', '']
block_lines += [
    '[mcp_servers.super-dev]', f'command = {json.dumps(py_exec)}', f'args = [{json.dumps(super_srv)}]', '',
    '[mcp_servers.memory-dev]', f'command = {json.dumps(py_exec)}', f'args = [{json.dumps(mem_srv)}]',
    '# END PIWD005-AI MCP', '',
]
block = '\n'.join(block_lines)
if '[mcp_servers.super-dev]' in cleaned or '[mcp_servers.memory-dev]' in cleaned:
    new_toml = cleaned if cleaned.endswith('\n') or not cleaned else cleaned + '\n'
    print('ℹ Preserved existing unmanaged [mcp_servers.*] entries in ~/.codex/config.toml.')
else:
    sep = '' if (not cleaned or cleaned.endswith('\n\n')) else ('\n' if cleaned.endswith('\n') else '\n\n')
    new_toml = (cleaned + sep + block) if cleaned else block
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
        PRE_BACKUP_DIR="$HOME/.local/share/piwd005-ai/pre_install_backups"
        for rel_g in ".gemini/GEMINI.md" ".gemini/config/GEMINI.md" ".gemini/config/AGENTS.md"; do
            target_g="$HOME/$rel_g"
            saved_g="$PRE_BACKUP_DIR/$rel_g"
            absent_marker="$PRE_BACKUP_DIR/${rel_g}.absent"
            if [ ! -f "$saved_g" ] && [ ! -f "$absent_marker" ]; then
                mkdir -p "$(dirname "$saved_g")"
                if [ -f "$target_g" ]; then
                    cp -a "$target_g" "$saved_g"
                else
                    : > "$absent_marker"
                fi
            fi
        done
        backup_if_exists "$HOME/.gemini/GEMINI.md"
        backup_if_exists "$HOME/.gemini/config/GEMINI.md"
        backup_if_exists "$HOME/.gemini/config/AGENTS.md"
        backup_if_exists "$HOME/.codex/AGENTS.md"
        backup_if_exists "$HOME/.claude/CLAUDE.md"
        mkdir -p "$HOME/.gemini" "$HOME/.gemini/config"
        cp "$SCRIPT_DIR/GEMINI.md" "$HOME/.gemini/GEMINI.md"
        cp "$SCRIPT_DIR/GEMINI.md" "$HOME/.gemini/config/GEMINI.md"
        cp "$SCRIPT_DIR/AGENTS.md" "$HOME/.gemini/config/AGENTS.md"

        # Use managed markers in ~/.codex/AGENTS.md and ~/.claude/CLAUDE.md so personal user rules are preserved
        PIWD_AGENTS_SRC="$SCRIPT_DIR/AGENTS.md" "$VENV_PY" -c "
import os, tempfile

def _strip_block(text, begin_m, end_m):
    lines = text.splitlines(keepends=True)
    out, in_blk, removed = [], False, False
    for ln in lines:
        s = ln.strip()
        if not in_blk and s == begin_m:
            in_blk, removed = True, True
            if out and out[-1].strip() == '' and len(out) >= 2 and out[-2].strip() != '':
                out.pop()
            continue
        if in_blk:
            if s == end_m:
                in_blk = False
            continue
        out.append(ln)
    if not removed:
        return text
    while out and out[-1].strip() == '' and (len(out) == 1 or out[-2].strip() == ''):
        out.pop()
    return ''.join(out)

src_txt = open(os.environ['PIWD_AGENTS_SRC'], 'r', encoding='utf-8').read().rstrip()
managed = '<!-- BEGIN PIWD005-AI RULES -->\n' + src_txt + '\n<!-- END PIWD005-AI RULES -->\n'

for rel in ('~/.codex/AGENTS.md', '~/.claude/CLAUDE.md'):
    dst = os.path.expanduser(rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    cur = open(dst, 'r', encoding='utf-8').read() if os.path.isfile(dst) else ''
    cleaned = _strip_block(cur, '<!-- BEGIN PIWD005-AI RULES -->', '<!-- END PIWD005-AI RULES -->')
    sep = '' if (not cleaned or cleaned.endswith('\n\n')) else ('\n' if cleaned.endswith('\n') else '\n\n')
    out = (cleaned + sep + managed) if cleaned else managed
    fd, tmp = tempfile.mkstemp(prefix='.piwd_rules_', dir=os.path.dirname(dst))
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(out)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, dst)
"
        echo "✓ Global rules synced across Antigravity (~/.gemini/), Codex (~/.codex/AGENTS.md managed block), and Claude (~/.claude/CLAUDE.md managed block)."
    else
        echo "ℹ Skipped updating global client rules (pass --with-rules to sync ~/.gemini/, ~/.codex/, and ~/.claude/)."
    fi
else
    echo "[DRY-RUN] Would install deep laws doc, plugin rules, client MCP templates (and global rules/MCP clients if flagged)"
fi

echo ""
echo "=========================================================="
if [ "$DRY_RUN" -eq 1 ]; then
    echo "🎉 DRY-RUN COMPLETE: No files were modified."
else
    echo "🎉 SUCCESS: piwd005-Ai Developer Suite installed and verified (pack=$PACK)!"
    echo "Files/directories managed:"
    echo "  - Venv, core, plugins, docs: ~/.local/share/piwd005-ai/{venv,src,plugins,docs,installed_skills.txt}"
    echo "  - CLI binaries:              ~/.local/bin/{super-dev,odoo-dev} (PATH in ~/.bashrc / ~/.zshrc if added)"
    echo "  - Skills:                    ~/.gemini/config/skills/, ~/.agents/skills/, ~/.claude/skills/"
    echo "  - Antigravity/Codex MCP:     ~/.gemini/config/mcp_config.json, ~/.gemini/antigravity/mcp/, ~/.codex/mcp_servers.piwd005.toml"
    [ "$WITH_MCP_CLIENTS" -eq 1 ] && echo "  - MCP client configs:        ~/.claude.json, ~/.codex/config.toml"
    [ "$WITH_RULES" -eq 1 ] && echo "  - Client rules:              ~/.gemini/GEMINI.md, ~/.gemini/config/{GEMINI,AGENTS}.md, ~/.codex/AGENTS.md, ~/.claude/CLAUDE.md"
    echo "Backups (if any pre-existing files existed): $BACKUP_ROOT"
fi
echo "=========================================================="
echo "To verify:"
if [ "$PACK" = "odoo" ] || [ "$PACK" = "all" ]; then
    echo "  super-dev doctor && odoo-dev doctor"
else
    echo "  super-dev doctor"
fi
