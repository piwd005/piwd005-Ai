"""Stack-aware architectural blueprints, non-vacuous polyglot test generator, safe PHP scaffolding, and DOCX reports."""

import ast
import json
import os
import re
import tempfile
from typing import Callable, List, Optional

from . import docx_report, intelligence, security, verifier, web_qa


def _sample_arg_for_annotation(ann: Optional[ast.AST], arg_name: str) -> str:
    if ann is not None and hasattr(ast, "unparse"):
        t = ast.unparse(ann).lower()
        if t in ("int", "float"):
            return "1" if t == "int" else "1.0"
        if t == "bool":
            return "True"
        if t == "str":
            return f'"sample_{arg_name}"'
        if t.startswith(("list", "sequence")):
            return "[]"
        if t.startswith(("dict", "mapping")):
            return "{}"
    low = arg_name.lower()
    if any(k in low for k in ("id", "count", "limit", "port", "num")):
        return "1"
    if any(k in low for k in ("flag", "enabled", "is_", "has_", "allow")):
        return "False"
    return f'"sample_{arg_name}"'


def super_blueprint(
    name: str,
    blueprint_type: str = "fullstack",
    stack: str = "FastAPI + React + PostgreSQL",
    target_path: Optional[str] = None,
) -> str:
    """Generate a stack-aware C4 Architectural Blueprint, ER model, state machine, and API/event matrix."""
    clean_name = re.sub(r"[^A-Za-z0-9_]", "", name.replace(" ", "_")) or "Service"
    btype = (blueprint_type or "fullstack").strip().lower()
    stack_low = (stack or "").lower()

    repo_context_block = ""
    if target_path:
        ok_t, t_msg = security.validate_dir_or_file(target_path)
        if ok_t:
            intel = intelligence.analyze_project_intelligence(t_msg)
            repo_context_block = (
                f"\n## 0. Grounded Codebase Context ({os.path.basename(t_msg)})\n"
                f"- **Detected Stacks**: {', '.join(intel.get('stacks', []))}\n"
                f"- **Existing Models**: {', '.join(intel.get('db_models', [])[:8]) or 'None detected'}\n"
                f"- **Existing Endpoints**: {', '.join(intel.get('api_endpoints', [])[:8]) or 'None detected'}\n"
            )

    if btype == "mobile" or any(k in stack_low for k in ("android", "kotlin", "compose", "flutter")):
        topology = """```mermaid
graph TD
    UI["Compose / Flutter UI (StateFlow / Riverpod)"] -->|User Intent| VM["ViewModel / State Notifier"]
    VM -->|UseCase| Repo["Repository Boundary (Offline-First)"]
    Repo -->|Local Cache| Room["Room / SQLite Encrypted Store"]
    Repo -->|HTTPS + Cert Pinning| API["Backend API Gateway"]
    Work["WorkManager Background Sync"] --> Repo
```"""
        contract = """| Layer | Contract | Timeout / Policy | Security |
| :--- | :--- | :--- | :--- |
| `UI -> ViewModel` | Sealed UiState (`Loading`, `Ready`, `Error`) | `collectAsStateWithLifecycle()` | Zero secrets in logs |
| `Repo -> API` | Retrofit/OkHttp JSON + DTO mapper | `connect/read/write <= 15s` | HTTPS only, no cleartext |
| `Repo -> Local` | Room DAO + explicit `Migration(v1, v2)` | Transactional `@Transaction` | EncryptedSharedPreferences / Keystore |
| `Background` | WorkManager `ExistingPeriodicWorkPolicy` | Exponential backoff | NetworkConstraint.CONNECTED |"""
        directives = """1. **Unidirectional Data Flow**: Keep Composables stateless; hoist state into `ViewModel` (`StateFlow`).
2. **Offline-First & Migrations**: Never use `fallbackToDestructiveMigration()` in production; write explicit Room migrations.
3. **Android Security**: Enforce `android:usesCleartextTraffic="false"`, Keystore-backed tokens, and bounded OkHttp timeouts."""
    elif btype in ("microservice", "event-driven") or "kafka" in stack_low or "rabbitmq" in stack_low:
        topology = f"""```mermaid
graph TD
    Client["API Gateway / Ingress"] -->|Idempotent Command| Svc["{clean_name} Service ({stack.split('+')[0].strip()})"]
    Svc -->|Single ACID Tx| DB[("Primary DB + Outbox Table")]
    Relay["Outbox Relay Worker"] -->|Poll / CDC| Broker["Event Broker (Kafka / RabbitMQ)"]
    Broker -->|At-Least-Once| Consumer["Downstream Consumers (Idempotent)"]
    Consumer -->|Poison Messages| DLQ["Dead Letter Queue + Alerting"]
```"""
        contract = f"""| Interface | Type | Reliability Guarantee | Description |
| :--- | :--- | :--- | :--- |
| `POST /api/v1/{clean_name.lower()}` | Sync Command | `X-Idempotency-Key` | Validates, persists state + Outbox row atomically |
| `GET /api/v1/{clean_name.lower()}/:id` | Read Query | Cursor / Read-Replica | Returns current aggregate projection |
| `{clean_name.lower()}.state_changed.v1` | Domain Event | Transactional Outbox | Published with `event_id`, `occurred_at`, `trace_id` |
| `{clean_name.lower()}.dlq` | Dead Letter | Bounded Retries + Replay | Captures poison events after max backoff attempts |"""
        directives = """1. **Transactional Outbox**: Write domain state and outbox event in the same database transaction; never dual-write DB + broker.
2. **Idempotency Keys**: Deduplicate both HTTP mutations (`X-Idempotency-Key`) and event consumers (`processed_events` PK).
3. **Circuit Breakers & Graceful Shutdown**: Drain in-flight consumers on `SIGTERM` and trip circuit breakers on downstream timeouts."""
    elif btype == "odoo" or "odoo" in stack_low:
        topology = """```mermaid
graph TD
    User["ERP Web / Mobile Client (OWL 2.0)"] -->|JSON-RPC| Controller["Odoo Model / HTTP Controller"]
    Controller -->|ORM + Record Rules| Model["models.Model (_name, mail.thread)"]
    Model -->|Indexed FKs + Constraints| PG[("PostgreSQL (Multi-Company Isolated)")]
    Model -->|Stock / Accounting| Ledger["account.move / stock.valuation.layer"]
```"""
        contract = f"""| Surface | Identifier | Access / Group | Integrity Rule |
| :--- | :--- | :--- | :--- |
| `Model` | `{clean_name.lower().replace('_', '.')}` | `ir.model.access.csv` + multi-company `ir.rule` | `check_company=True`, `index=True` on line FKs |
| `Views` | `<list>`, `<form>`, `<search>` | `base.group_user` | `<chatter/>`, direct `invisible`/`readonly`, no `<tree>` |
| `Actions` | `action_confirm`, `action_done`, `action_cancel` | State-validated | Enforce balanced journal entries / stock moves |
| `Gate` | `odoo-dev pre-upgrade` | Local `-u` + UAT | Zero SQLi, zero ghost files, desktop+mobile screenshots |"""
        directives = """1. **Odoo 19/20 Standards**: Use `<list>`, `<chatter/>`, `_compute_display_name()`, `@api.model_create_multi`, and `odoo.tools.SQL`.
2. **Multi-Company Isolation**: Include `company_id` + `ir.rule` and validate cross-company links with `check_company=True`.
3. **Pre-Upgrade Gate**: Pass `odoo-dev pre-upgrade` and local `-u <module> --stop-after-init` before deployment."""
    elif btype == "cli" or btype == "library":
        topology = """```mermaid
graph TD
    CLI["CLI Parser / Entrypoint"] -->|Validated Args| Core["Core Domain Engine"]
    Core -->|Config & Env| Settings["12-Factor Env & Path Containment"]
    Core -->|Persistence| Store["Local SQLite / Atomic File Store"]
    Core -->|Structured Output| Out["JSON / Human Report + Exit Codes"]
```"""
        contract = """| Command / API | Exit Code | Input Validation | Output |
| :--- | :--- | :--- | :--- |
| `run` | `0` ok / `1` fail / `2` usage | Strict path & arg validation | Deterministic JSON or summary |
| `verify` | `0` pass / `1` defect | Bounded read + scrubbed env | Actionable diagnostics |"""
        directives = """1. **Atomic I/O & Exit Codes**: Write output atomically via temp-file + `fsync` + `os.replace`; return deterministic non-zero exit codes on failure.
2. **Secret Hygiene**: Never log credentials or pass secrets on CLI flags; read from environment variables."""
    else:
        topology = f"""```mermaid
graph TD
    User["End User / Client App"] -->|HTTPS / REST / WebSocket| API["API Gateway / Backend ({stack.split('+')[0].strip()})"]
    API -->|Auth / Session Cache| Cache["Redis In-Memory Cache"]
    API -->|Async Job Queue| Worker["Background Task Worker"]
    API -->|Transactional Persistence| DB[("Relational Database ({stack.split('+')[-1].strip()})")]
    Worker -->|State / Status| DB
```"""
        contract = f"""| Method | Path | Required Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/{clean_name.lower()}` | Authenticated | Create new record (Accepts JSON body) |
| `GET` | `/api/v1/{clean_name.lower()}` | Authenticated | List paginated records (Supports limit, cursor) |
| `GET` | `/api/v1/{clean_name.lower()}/:id` | Authenticated | Retrieve single record details |
| `PATCH` | `/api/v1/{clean_name.lower()}/:id` | Owner / Admin | Update mutable fields |
| `DELETE` | `/api/v1/{clean_name.lower()}/:id` | Owner / Admin | Soft delete record |"""
        directives = """1. **Idempotency Keys**: Enforce `X-Idempotency-Key` header on all mutation endpoints (`POST`, `PATCH`).
2. **Transaction Isolation**: Wrap multi-table modifications inside `BEGIN ... COMMIT` with sorted-ID `SELECT FOR UPDATE` locking.
3. **Cursor-Based Pagination**: Prohibit unbounded `OFFSET` queries on high-volume tables. Use `WHERE id > :cursor LIMIT 50`.
4. **Input Validation**: Enforce strict schema validation (e.g. Pydantic v2 / Zod) before database operations."""

    return f"""# Architectural Pre-Flight Blueprint: {name}
Stack: {stack}
Architecture Type: {btype.capitalize()}
{repo_context_block}
## 1. C4 Context & Container Topology
{topology}

## 2. Entity-Relationship Data Model
```mermaid
erDiagram
    {clean_name.upper()} ||--o{{ {clean_name.upper()}_ITEM : contains
    USER ||--o{{ {clean_name.upper()} : creates

    USER {{
        uuid id PK
        string email
        string hashed_password
        datetime created_at
    }}

    {clean_name.upper()} {{
        uuid id PK
        uuid user_id FK
        string title
        string status
        decimal total_amount
        datetime created_at
        datetime updated_at
    }}

    {clean_name.upper()}_ITEM {{
        uuid id PK
        uuid {clean_name.lower()}_id FK
        string item_name
        int quantity
        decimal unit_price
    }}
```

## 3. State Machine Lifecycle
```mermaid
stateDiagram-v2
    [*] --> DRAFT : Create Initial Record
    DRAFT --> PENDING_REVIEW : submit() [Validate Schema]
    PENDING_REVIEW --> APPROVED : approve() [Authorization Verified]
    PENDING_REVIEW --> REJECTED : reject() [Reason Logged]
    APPROVED --> PROCESSING : execute() [Spawn Async Task]
    PROCESSING --> COMPLETED : on_success() [Commit DB Transaction]
    PROCESSING --> FAILED : on_error() [Trigger Rollback]
    COMPLETED --> [*]
    FAILED --> [*]
    REJECTED --> [*]
```

## 4. API Contract & Endpoint Matrix
{contract}

## 5. Security & Concurrency Directives
{directives}
"""


def super_php_scaffold(
    framework: str,
    component_type: str,
    name: str,
    output_dir: Optional[str] = None,
    overwrite: bool = False,
) -> str:
    """Scaffold production-grade PHP components for Laravel and CodeIgniter with non-clobbering atomic writes."""
    clean_name = re.sub(r"[^A-Za-z0-9_]", "", name)
    framework = framework.lower()
    component_type = component_type.lower()

    content = ""
    filename = f"{clean_name}.php"

    if framework == "laravel":
        if component_type == "action":
            filename = f"{clean_name}Action.php"
            content = f"""<?php

namespace App\\Actions;

use Illuminate\\Support\\Facades\\DB;
use Illuminate\\Support\\Facades\\Log;
use Throwable;

/**
 * {clean_name}Action
 * Single-responsibility Action class for enterprise business workflows.
 */
class {clean_name}Action
{{
    /**
     * Execute the domain action inside a database transaction with deadlock retries.
     *
     * @param array $payload
     * @return mixed
     * @throws Throwable
     */
    public function execute(array $payload): mixed
    {{
        return DB::transaction(function () use ($payload) {{
            Log::info('{clean_name}Action initiated', ['payload_keys' => array_keys($payload)]);

            // TODO: Implement domain logic with zero N+1 queries
            $result = true;

            Log::info('{clean_name}Action completed successfully');
            return $result;
        }}, 5); // 5 retry attempts on PostgreSQL/MySQL deadlock
    }}
}}
"""
        elif component_type == "request":
            filename = f"{clean_name}Request.php"
            content = f"""<?php

namespace App\\Http\\Requests;

use Illuminate\\Foundation\\Http\\FormRequest;

/**
 * {clean_name}Request
 * Strictly validated form request with deny-by-default policy authorization.
 */
class {clean_name}Request extends FormRequest
{{
    public function authorize(): bool
    {{
        // Deny-by-default server-side authorization; bind to your domain Policy/Gate:
        return $this->user()?->can('create', \\App\\Models\\{clean_name}::class) ?? false;
    }}

    public function rules(): array
    {{
        return [
            // 'title' => ['required', 'string', 'max:255'],
            // 'amount' => ['required', 'numeric', 'min:0'],
        ];
    }}

    public function messages(): array
    {{
        return [
            // 'title.required' => 'The title field is mandatory.',
        ];
    }}
}}
"""
        elif component_type == "resource":
            filename = f"{clean_name}Resource.php"
            content = f"""<?php

namespace App\\Http\\Resources;

use Illuminate\\Http\\Request;
use Illuminate\\Http\\Resources\\Json\\JsonResource;

/**
 * {clean_name}Resource
 * API serialization layer with defensive eager loading checks.
 */
class {clean_name}Resource extends JsonResource
{{
    public function toArray(Request $request): array
    {{
        return [
            'id' => $this->id,
            'created_at' => $this->created_at?->toIso8601String(),
            'updated_at' => $this->updated_at?->toIso8601String(),
            // Eager-loaded relationship defense:
            // 'items' => ItemResource::collection($this->whenLoaded('items')),
        ];
    }}
}}
"""
        elif component_type == "model":
            filename = f"{clean_name}.php"
            content = f"""<?php

namespace App\\Models;

use Illuminate\\Database\\Eloquent\\Model;
use Illuminate\\Database\\Eloquent\\Factories\\HasFactory;
use Illuminate\\Database\\Eloquent\\SoftDeletes;

/**
 * {clean_name}
 * Production Eloquent model with mass-assignment defense and strict casting.
 */
class {clean_name} extends Model
{{
    use HasFactory, SoftDeletes;

    // Eloquent resolves table name via Str::pluralStudly(); set protected $table explicitly if non-standard.
    // protected $table = '...';

    protected $fillable = [
        // 'title',
        // 'status',
    ];

    protected $casts = [
        'created_at' => 'datetime',
        'updated_at' => 'datetime',
        'deleted_at' => 'datetime',
    ];

    public function scopeActive($query)
    {{
        return $query->where('status', 'active');
    }}
}}
"""
        else:
            return f"Error: Unknown Laravel component type '{component_type}'. Supported: action, request, resource, model."

    elif framework in ("ci3", "codeigniter3", "codeigniter"):
        if component_type == "service":
            filename = f"{clean_name}_service.php"
            content = f"""<?php
defined('BASEPATH') OR exit('No direct script access allowed');

/**
 * {clean_name}_service
 * Service layer for CodeIgniter 3 to decouple business logic from controllers.
 */
class {clean_name}_service {{

    protected $CI;

    public function __construct() {{
        $this->CI =& get_instance();
        $this->CI->load->database();
    }}

    public function process(array $data) {{
        $this->CI->db->trans_start();
        $this->CI->db->trans_complete();

        if ($this->CI->db->trans_status() === FALSE) {{
            log_message('error', '{clean_name}_service: Transaction rolled back');
            return FALSE;
        }}

        return TRUE;
    }}
}}
"""
        elif component_type == "repository":
            filename = f"{clean_name}_repository.php"
            content = f"""<?php
defined('BASEPATH') OR exit('No direct script access allowed');

/**
 * {clean_name}_repository
 * Data access repository for CodeIgniter 3 eliminating raw SQL queries.
 */
class {clean_name}_repository {{

    protected $CI;
    protected $table = '{clean_name.lower()}s';

    public function __construct() {{
        $this->CI =& get_instance();
        $this->CI->load->database();
    }}

    public function find_by_id($id) {{
        return $this->CI->db->get_where($this->table, array('id' => $id))->row_array();
    }}

    public function get_active($limit = 50, $offset = 0) {{
        return $this->CI->db->where('status', 'active')
                            ->limit($limit, $offset)
                            ->get($this->table)
                            ->result_array();
    }}
}}
"""
        elif component_type == "controller":
            filename = f"{clean_name}.php"
            content = f"""<?php
defined('BASEPATH') OR exit('No direct script access allowed');

/**
 * {clean_name}
 * Thin REST-ready controller for CodeIgniter 3.
 */
class {clean_name} extends CI_Controller {{

    public function __construct() {{
        parent::__construct();
        $this->load->library('form_validation');
    }}

    public function index() {{
        $this->output
            ->set_content_type('application/json')
            ->set_output(json_encode(array('status' => 'ok', 'service' => '{clean_name}')));
    }}
}}
"""
        else:
            return f"Error: Unknown CodeIgniter component type '{component_type}'. Supported: service, repository, controller."

    elif framework in ("ci4", "codeigniter4"):
        if component_type == "model":
            filename = f"{clean_name}Model.php"
            content = f"""<?php

namespace App\\Models;

use CodeIgniter\\Model;

/**
 * {clean_name}Model
 * Modern CodeIgniter 4 Model with automatic validation and timestamps.
 */
class {clean_name}Model extends Model
{{
    protected $table            = '{clean_name.lower()}s';
    protected $primaryKey       = 'id';
    protected $useAutoIncrement = true;
    protected $returnType       = 'array';
    protected $useSoftDeletes   = false;
    protected $protectFields    = true;
    protected $allowedFields    = [];

    protected $useTimestamps = true;
    protected $dateFormat    = 'datetime';
    protected $createdField  = 'created_at';
    protected $updatedField  = 'updated_at';

    protected $validationRules      = [];
    protected $validationMessages   = [];
    protected $skipValidation       = false;
    protected $cleanValidationRules = true;
}}
"""
        elif component_type == "controller":
            filename = f"{clean_name}.php"
            content = f"""<?php

namespace App\\Controllers;

use App\\Controllers\\BaseController;
use CodeIgniter\\HTTP\\ResponseInterface;

/**
 * {clean_name}
 * CodeIgniter 4 Controller with JSON response helpers.
 */
class {clean_name} extends BaseController
{{
    public function index(): ResponseInterface
    {{
        return $this->response->setJSON([
            'status'  => 'success',
            'message' => '{clean_name} API ready',
        ]);
    }}
}}
"""
        else:
            return f"Error: Unknown CI4 component type '{component_type}'. Supported: model, controller."

    else:
        return f"Error: Unsupported framework '{framework}'. Supported: laravel, ci3, ci4."

    if output_dir:
        dest_path = os.path.join(output_dir, filename)
        ok_wr, wr_msg = security.atomic_write_text(dest_path, content, must_not_exist=not overwrite)
        if not ok_wr:
            return wr_msg
        return f"✓ Successfully scaffolded {framework.upper()} {component_type} to: {wr_msg}\n\n{content}"

    return f"// Scaffolding: {framework.upper()} {component_type.upper()} ({filename})\n\n{content}"


def super_test_gen(source_file: str, output_path: Optional[str] = None) -> str:
    """Generate non-vacuous unit test skeletons (zero fake assert True) for Python, PHP, or TypeScript/JS."""
    ok_src, src_msg = security.validate_read_path(source_file)
    if not ok_src:
        return src_msg
    src = src_msg

    ext = os.path.splitext(src)[1].lower()
    base = os.path.splitext(os.path.basename(src))[0]
    with open(src, "r", encoding="utf-8", errors="replace") as f:
        code = f.read()

    if ext == ".py":
        tree = ast.parse(code)
        func_nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
        out: List[str] = [
            f'"""Unit tests for {base}."""',
            "",
            "import importlib.util",
            "from pathlib import Path",
            "import pytest",
            "",
            f'_SRC = Path(__file__).resolve().parent / "{os.path.basename(src)}"',
            "",
            "",
            "def _load_target():",
            '    spec = importlib.util.spec_from_file_location("target_mod", _SRC)',
            "    mod = importlib.util.module_from_spec(spec)",
            "    spec.loader.exec_module(mod)",
            "    return mod",
            "",
            "",
        ]
        if func_nodes:
            for fn in func_nodes:
                sample_args = ", ".join(_sample_arg_for_annotation(a.annotation, a.arg) for a in fn.args.args)
                out.extend([
                    f'@pytest.mark.skip(reason="Populate expected domain assertion for {fn.name}({sample_args})")',
                    f"def test_{fn.name}_contract():",
                    "    mod = _load_target()",
                    f"    result = mod.{fn.name}({sample_args})",
                    "    assert result is not None",
                    "",
                ])
        else:
            out.extend([
                f'@pytest.mark.skip(reason="Add concrete behavioral tests for {base}")',
                f"def test_{base}_module_loads():",
                "    mod = _load_target()",
                "    assert mod is not None",
                "",
            ])
        dest = output_path or os.path.join(os.path.dirname(src), f"test_{base}.py")
    elif ext == ".php":
        methods = re.findall(r"public\s+function\s+([a-zA-Z0-9_]+)\s*\(", code)
        out = ["<?php", "", "namespace Tests\\Unit;", "", "use Tests\\TestCase;", "", f"class {base}Test extends TestCase", "{"]
        for m in [x for x in methods if not x.startswith("__")] or ["basicBehavior"]:
            out.extend([
                f"    public function test_{m}(): void",
                "    {",
                f"        $this->markTestIncomplete('Implement domain assertions for {base}::{m}()');",
                "    }",
                "",
            ])
        out.append("}")
        dest = output_path or os.path.join(os.path.dirname(src), f"{base}Test.php")
    elif ext in (".ts", ".tsx", ".js", ".jsx"):
        fns = re.findall(r"export\s+(?:async\s+)?function\s+([a-zA-Z0-9_]+)", code)
        out = ["import { describe, it, expect } from 'vitest';", "", f"describe('{base}', () => {{"]
        for fn in fns or ["behavior"]:
            out.extend([
                f"  it.skip('handles {fn}', () => {{",
                f"    throw new Error('TODO: assert real contract for {fn}()');",
                "  });",
            ])
        out.append("});")
        dest = output_path or os.path.join(os.path.dirname(src), f"{base}.test{ext}")
    else:
        return f"Unsupported file extension for test-gen: {ext}"

    content = "\n".join(out) + "\n"
    if output_path:
        ok_wr, wr_msg = security.atomic_write_text(dest, content, must_not_exist=True)
        if not ok_wr:
            return wr_msg
        return f"✓ Generated starter test suite at: {wr_msg}\n\n{content}"
    return content


def super_audit_report(
    target_path: str = ".",
    out_docx: Optional[str] = None,
    url: Optional[str] = None,
    run_tests: bool = False,
    sync_playwright_fn: Optional[Callable] = None,
    no_url_db: bool = False,
    issues_only: bool = False,
    approve_tests: bool = False,
) -> str:
    """Unified Polyglot Engineering Audit & .docx Report (Context + Verify + Ops + Git + Optional Web Screening)."""
    from datetime import date

    ok_t, target_or_err = security.validate_dir_or_file(target_path)
    if not ok_t:
        return target_or_err
    root = target_or_err
    if out_docx:
        ok_doc, doc_msg = security.validate_write_path(out_docx)
        if not ok_doc:
            return doc_msg
        out_docx = doc_msg

    ctx = json.loads(verifier.super_context(root))
    ver_out = verifier.super_verify(root, run_tests=run_tests, approve_tests=approve_tests)
    ops_out = verifier.super_ops_audit(root)
    git_out = verifier.super_git_audit(root)
    shot_dir = tempfile.mkdtemp(prefix="super_audit_", dir=str(security.get_private_tmp_dir())) if url else None
    web_out = web_qa.super_web_audit(url, shot_dir=shot_dir, sync_playwright_fn=sync_playwright_fn, no_url_db=no_url_db, issues_only=issues_only) if url else None

    ver_status = "FAIL" if "OVERALL VERIFY VERDICT: FAIL" in ver_out else "PASS"
    ops_status = "FAIL" if "VERDICT: FAIL" in ops_out else "PASS"
    git_status = "INFO" if git_out.startswith("Not a git repository") else ("FAIL" if "VERDICT: FAIL" in git_out else "PASS")
    web_status = ("FAIL" if "VERDICT: FAIL" in web_out else "PASS") if web_out else "INFO"

    def _pick_summary(txt: str, idx: int, default: str) -> str:
        lns = txt.splitlines()
        if not lns:
            return default
        return lns[idx] if len(lns) > abs(idx) else lns[-1]

    overall = "FAIL" if "FAIL" in (ver_status, ops_status, git_status, web_status) else "PASS"
    report_date = date.today().isoformat()
    if out_docx:
        dest = out_docx
    else:
        priv_dir = security.get_private_tmp_dir()
        tmp_doc = tempfile.NamedTemporaryFile(prefix=f"{os.path.basename(root)}_Audit_", suffix=".docx", dir=str(priv_dir), delete=False)
        dest = tmp_doc.name
        tmp_doc.close()
        os.chmod(dest, 0o600)

    rep = docx_report.DocxReport(
        f"Engineering Audit & Readiness Report — {os.path.basename(root)} ({report_date})",
        f"Stacks: {', '.join(ctx['stacks'])} | Branch: {ctx.get('git_branch') or 'N/A'} | Date: {report_date}",
    )
    rep.add_verdict_banner(overall)
    rep.add_heading("1. Executive Summary")
    rep.add_table(
        ["Gate", "Status", "Summary"],
        [
            ["Code & SAST Verification", ver_status, _pick_summary(ver_out, -2, ver_status)],
            ["DevOps / Container Hygiene", ops_status, _pick_summary(ops_out, 1, ops_status)],
            ["Git Pre-Review Audit", git_status, _pick_summary(git_out, -2, git_status)],
            ["Live Web Multi-Viewport QA", web_status, _pick_summary(web_out, -1, web_status) if web_out else "No target URL supplied (skipped)"],
        ],
        [2.2, 1.0, 4.0],
        status_col=1,
    )
    rep.add_heading("2. Codebase Inventory")
    rep.add_table(
        ["Property", "Detected Value"],
        [
            ["Path", root],
            ["Stacks", ", ".join(ctx["stacks"])],
            ["Configs", ", ".join(ctx["configs"]) or "None"],
            ["Env Keys (names only)", ", ".join(ctx["env_keys"][:15]) or "None"],
            ["Sample Entrypoints", ", ".join(ctx["entrypoints"][:12]) or "None"],
        ],
        [2.2, 5.0],
    )
    if web_out and shot_dir and (not issues_only or web_status == "FAIL"):
        rep.add_heading("3. Multi-Viewport Visual Evidence")
        for lbl, fn in [("Desktop (1440x900)", "super_audit_desktop.png"), ("Tablet (768x1024)", "super_audit_tablet.png"), ("Mobile (390x844)", "super_audit_mobile.png")]:
            shot = os.path.join(shot_dir, fn)
            if os.path.isfile(shot):
                cap = f"{lbl} — Multi-Viewport QA" if no_url_db else f"{lbl} — {url}"
                rep.add_evidence(shot, cap)
    summary = rep.save_and_verify(dest)
    return f"AUDIT REPORT GENERATED: {summary['path']} ({summary['bytes']} bytes) | VERDICT: {overall}"
