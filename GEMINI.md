# Lingyu Creative Studio 8.0-next (Antigravity + Gemini Edition)

This repository (`anstongao/lingyu-creativestudio-next`, branch `v8/antigravity-gemini`) is the canonical GitHub source of truth for **领域国际教育 · 图片与短视频创作工作室 8.0-next**, built on top of `leadingtoplondon/lingyu-creative-studio` (`7.1.0`, commit `f170bdecae4a8e753f48b4db8694d99888e846e0`) and adapted for unified execution across **Antigravity** and **Gemini**.

## Non-Negotiable Studio Invariants
1. **Explicit GitHub Boot Receipt (连接回执)**:
   - On every `/lingyu-boot` start, ALWAYS connect via `github-anstongao` MCP first and output a concise 3-line receipt in the first reply:
     - `[已连接 GitHub] anstongao/lingyu-creativestudio-next @ <branch> (<VERSION> | <sha7>)`
     - `[已加载] routes.json / GEMINI.md / agents/studio-director.md`
     - `[本次模式] <M1|M2|M3|M4|M5>（理由：<一句话>）`
2. **Five-Mode Adaptive Routing (`M1–M5`, see `platform/WORKFLOW_MODES.md`)**:
   - **`M1` (`chaining` / 严格双停顿)**: Preserves the original single-role two-stop gate (`S1 -> S2 -> S3 -> P1 -> P2` or `S1 -> S2 -> S3 -> V1 -> V2 -> V3`).
   - **`M2` (`routing` / 智能路由, default)**: Automatically classifies the request (`cover/value/topic/video/edit/audit/prompt`) and selects the most efficient mode from `M1/M3/M4/M5`.
   - **`M3` (`parallel` / 并行发散)**: Automatically spawns 3 independent subagents via `invoke_subagent` with contrasting creative directions, delivering 3 complete comparable proposals (`A / B / C`) in one round.
   - **`M4` (`orchestrator` / 总管-工人)**: Dynamically splits multi-asset / multi-platform packages into parallel worker subagents, then aligns and synthesizes deliverables.
   - **`M5` (`eval` / 生成-评审闭环)**: Automatically runs an isolated read-only reviewer subagent (`agents/review.md` + `skills/finish-review/SKILL.md`) and routes defects through `surgical-revision` (max 2 rounds) before presenting to the user.
   - **Invariant across ALL 5 modes**: The user **never** manually invokes `invoke_subagent`; the orchestrator handles all delegation automatically. Final selection and external publishing ALWAYS require explicit human approval (`automatic_selection: false`, `publish: false`).
3. **GitHub as Read-Only Method Base, Zero Private Data in GitHub**:
   - `agents/`, `skills/`, `routes.json`, `platform/`, and `tools/` hold only generic methodology, templates, and deterministic scripts.
   - Student Offer letters, personal names/contacts, brand original Logos, QR codes, and finished deliverables MUST NEVER be committed to GitHub.
4. **Google Drive `Lingyu-Vault/` for All Private Assets & Deliverables**:
   - Store brand assets (`00_BRAND_ASSETS`), per-case redacted files & handoff state (`01_ACTIVE_CASES`), deliverables (`02_DELIVERABLES`), QA evidence (`03_QA_AND_EVIDENCE`), handoffs (`04_HANDOFFS`), and backups (`05_SYSTEM_BACKUPS`) strictly in owner-only `Google Drive/Lingyu-Vault/`.
   - Verify every Drive upload with readback + SHA-256 check (`STORAGE_POLICY_DRIVE.md`).
5. **Honest Evidence & True Writer/Reviewer Separation**:
   - Distinguish `designed`, `drafted`, `persisted`, `inspected`, `executed`, `tested`, `verified_by_tool`, `verified_by_human`, and `untested`.
   - In Antigravity, final QA MUST run via an isolated read-only subagent (`platform/QA_SUBAGENT_PROTOCOL.md`) loading `agents/review.md` and `skills/finish-review/SKILL.md`.
6. **Zero Local Account Pollution**:
   - Never modify `~/.gitconfig`, macOS Keychain, `gh auth`, or `~/.ssh`. Use `github-anstongao` MCP for remote GitHub access and `gdrive` CLI for Drive access.

## Progressive Loading Map
- Always load first: `VERSION`, `routes.json`, `GEMINI.md`, `agents/studio-director.md`.
- Five-mode orchestration spec: `platform/WORKFLOW_MODES.md`.
- Per-role / per-mode loading: consult `routes.json -> modes[M1..M5]` and `pipelines[task][role]`; load ONLY the active `agents/<role>.md` and `skills/<skill>/SKILL.md`.
- Poster proofing & composition tools: `tools/visual_proof.py` (160px blind-check, 360px check, 3-up board), `tools/qr_verify.py` (QR decode & quiet-zone check), `tools/raster.py` (lossless RGBA envelope composition).
- Video pipeline guide & tools: `platform/VIDEO_PIPELINE_V8.md` and `tools/video_roughcut.py` (ffmpeg A/B/C roughcut & mute-frame checker).
- Independent QA protocol: `platform/QA_SUBAGENT_PROTOCOL.md`.
- Drive storage & backup policy: `STORAGE_POLICY_DRIVE.md`.
