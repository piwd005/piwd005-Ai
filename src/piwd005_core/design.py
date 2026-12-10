"""Architectural blueprint, polyglot test generator, PHP scaffolding, and unified audit DOCX builder."""

import ast
import json
import os
import re
import sys
import tempfile
from typing import Callable, Optional

from . import security, verifier, web_qa


def super_blueprint(name: str, blueprint_type: str = "fullstack", stack: str = "FastAPI + React + PostgreSQL") -> str:
    """Generate a production-ready C4 Architectural Blueprint, Entity-Relationship model, and API matrix."""
    clean_name = re.sub(r"[^A-Za-z0-9_]", "", name.replace(" ", "_"))
    return f"""# Architectural Pre-Flight Blueprint: {name}
Stack: {stack}
Architecture Type: {blueprint_type.capitalize()}

## 1. C4 Context & Container Topology
```mermaid
graph TD
    User["End User / Client App"] -->|HTTPS / REST / WebSocket| API["API Gateway / Backend ({stack.split('+')[0].strip()})"]
    API -->|Auth / Session Cache| Cache["Redis In-Memory Cache"]
    API -->|Async Job Queue| Worker["Background Task Worker"]
    API -->|Transactional Persistence| DB[("Relational Database ({stack.split('+')[-1].strip()})")]
    Worker -->|State / Status| DB
```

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
| Method | Path | Required Role | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/{clean_name.lower()}` | Authenticated | Create new record (Accepts JSON body) |
| `GET` | `/api/v1/{clean_name.lower()}` | Authenticated | List paginated records (Supports limit, cursor) |
| `GET` | `/api/v1/{clean_name.lower()}/:id` | Authenticated | Retrieve single record details |
| `PATCH`| `/api/v1/{clean_name.lower()}/:id` | Owner / Admin | Update mutable fields |
| `DELETE`|`/api/v1/{clean_name.lower()}/:id`| Owner / Admin | Soft delete record |

## 5. Security & Concurrency Directives
1. **Idempotency Keys**: Enforce `X-Idempotency-Key` header on all mutation endpoints (`POST`, `PATCH`).
2. **Transaction Isolation**: Wrap multi-table modifications inside `BEGIN ... COMMIT` with explicit row-level locking where concurrent updates are expected.
3. **Cursor-Based Pagination**: Prohibit unbounded `OFFSET` queries on high-volume tables. Use `WHERE id > :cursor LIMIT 50`.
4. **Input Validation**: Enforce strict schema validation (e.g. Pydantic v2 / Zod) before database operations.
"""


def super_php_scaffold(framework: str, component_type: str, name: str, output_dir: Optional[str] = None) -> str:
    """Scaffold production-grade PHP components for Laravel and CodeIgniter with path-contained atomic writes."""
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
        ok_wr, wr_msg = security.atomic_write_text(dest_path, content, must_not_exist=False)
        if not ok_wr:
            return wr_msg
        return f"✓ Successfully scaffolded {framework.upper()} {component_type} to: {wr_msg}\n\n{content}"

    return f"// Scaffolding: {framework.upper()} {component_type.upper()} ({filename})\n\n{content}"


def super_test_gen(source_file: str, output_path: Optional[str] = None) -> str:
    """Generate starter unit test skeletons for Python (pytest), PHP (Laravel/PHPUnit), or TypeScript/JS."""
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
        funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
        out = [f'"""Unit tests for {base}."""', "", "import pytest", "", ""]
        for fn in funcs or ["example"]:
            out.extend([f"def test_{fn}_basic():", f"    # TODO: call {fn}(...) with valid and edge-case inputs", "    assert True", ""])
        dest = output_path or os.path.join(os.path.dirname(src), f"test_{base}.py")
    elif ext == ".php":
        methods = re.findall(r"public\s+function\s+([a-zA-Z0-9_]+)\s*\(", code)
        out = ["<?php", "", "namespace Tests\\Unit;", "", "use Tests\\TestCase;", "", f"class {base}Test extends TestCase", "{"]
        for m in [x for x in methods if not x.startswith("__")] or ["basicBehavior"]:
            out.extend([f"    public function test_{m}(): void", "    {", f"        // TODO: verify {base}::{m}()", "        $this->assertTrue(true);", "    }", ""])
        out.append("}")
        dest = output_path or os.path.join(os.path.dirname(src), f"{base}Test.php")
    elif ext in (".ts", ".tsx", ".js", ".jsx"):
        fns = re.findall(r"export\s+(?:async\s+)?function\s+([a-zA-Z0-9_]+)", code)
        out = ["import { describe, it, expect } from 'vitest';", "", f"describe('{base}', () => {{"]
        for fn in fns or ["behavior"]:
            out.extend([f"  it('handles {fn}', () => {{", "    expect(true).toBe(true);", "  });"])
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
) -> str:
    """Unified Polyglot Engineering Audit & .docx Report (Context + Verify + Ops + Git + Optional Web Screening)."""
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
    ver_out = verifier.super_verify(root, run_tests=run_tests)
    ops_out = verifier.super_ops_audit(root)
    git_out = verifier.super_git_audit(root)
    shot_dir = tempfile.mkdtemp(prefix="super_audit_", dir=str(security.get_private_tmp_dir())) if url else None
    web_out = web_qa.super_web_audit(url, shot_dir=shot_dir, sync_playwright_fn=sync_playwright_fn) if url else None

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
    if out_docx:
        dest = out_docx
    else:
        priv_dir = security.get_private_tmp_dir()
        tmp_doc = tempfile.NamedTemporaryFile(prefix=f"{os.path.basename(root)}_Audit_", suffix=".docx", dir=str(priv_dir), delete=False)
        dest = tmp_doc.name
        tmp_doc.close()
        os.chmod(dest, 0o600)

    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for sp in (
        os.path.join(repo_root, "skills", "odoo-uat-reporter", "scripts"),
        os.path.expanduser("~/.gemini/config/skills/odoo-uat-reporter/scripts"),
    ):
        if os.path.isdir(sp) and sp not in sys.path:
            sys.path.insert(0, sp)
    from odoo_docx_builder import UATDocxReport

    rep = UATDocxReport(
        f"Engineering Audit & Readiness Report — {os.path.basename(root)}",
        f"Stacks: {', '.join(ctx['stacks'])} | Branch: {ctx.get('git_branch') or 'N/A'} | Verdict: {overall}",
    )
    rep.add_heading("1. Executive Summary")
    rep.add_table(
        ["Gate", "Status", "Summary"],
        [
            ["Code & SAST Verification", ver_status, _pick_summary(ver_out, -2, ver_status)],
            ["DevOps / Container Hygiene", ops_status, _pick_summary(ops_out, 1, ops_status)],
            ["Git Pre-Review Audit", git_status, _pick_summary(git_out, -2, git_status)],
            ["Live Web Multi-Viewport QA", web_status, _pick_summary(web_out, -1, web_status) if web_out else "No --url supplied (skipped)"],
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
    if web_out and shot_dir:
        rep.add_heading("3. Multi-Viewport Visual Evidence")
        for lbl, fn in [("Desktop (1440x900)", "super_audit_desktop.png"), ("Tablet (768x1024)", "super_audit_tablet.png"), ("Mobile (390x844)", "super_audit_mobile.png")]:
            shot = os.path.join(shot_dir, fn)
            if os.path.isfile(shot):
                rep.add_evidence(shot, f"{lbl} — {url}")
    summary = rep.save_and_verify(dest)
    return f"AUDIT REPORT GENERATED: {summary['path']} ({summary['bytes']} bytes) | VERDICT: {overall}"
