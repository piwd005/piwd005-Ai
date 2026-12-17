# Piwd005-Ai Skill Library

This directory contains 61 modular skills (`SKILL.md` playbooks) organized into **16 Core Engineering Skills** (language-neutral workflow, debugging, TDD, security, DBA, architecture, and review) plus **Pack-Scoped Skills** mapped in [`../packs/`](../packs/) so `piwd route` loads at most 2–3 relevant skills for the detected project.

More about the skill format: https://agentskills.io

## Installation

Copy the skill directories into the skill folder used by your coding assistant (`.agents/skills/` for Codex/Antigravity, `.claude/skills/` for Claude Code), or run `./install.sh` from the repository root to install them alongside `piwd`, `packs/`, and the MCP servers.

## Usage

Once installed, restart your assistant session or run `piwd route "<task>" <project>` to inspect the top 3 skills selected for the active packs.
