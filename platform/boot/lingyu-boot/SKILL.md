---
name: lingyu-boot
description: 启动领域国际教育 · 图片与短视频创作工作室 8.0-next，通过 github-anstongao MCP 远程加载 anstongao/lingyu-creativestudio-next（v8/antigravity-gemini）的角色手册、18 项方法与路由表，严格执行单角色双停顿审批门禁，联动原生生图/盲看合成脚本、独立只读 QA 审校子代理与 Google Drive Lingyu-Vault 私有资产/成品备份库。
---

# lingyu-boot

1. **远程加载工作室核心（只读）**：使用 `github-anstongao` MCP 从 `anstongao/lingyu-creativestudio-next`（分支 `v8/antigravity-gemini`）读取 `VERSION`、`GEMINI.md`、`routes.json` 和 `agents/studio-director.md`。严禁修改本机 `~/.gitconfig`、macOS 钥匙串、`gh auth` 或 `~/.ssh`；严禁将学生原信、姓名、联系方式、品牌原 Logo 或二维码写入 GitHub。
2. **严格遵守单角色双停顿门禁**：
   - 新任务第一条回复**只允许 S1 选题策划分析**（1 个判断、依据、最大风险、1 个确认问题）并立即停止；严禁在未确认分析前给三案、出图、做视频或替用户选案。
   - 按 `routes.json` 的 `pipelines[task][role]` 逐角色按需加载对应 `agents/<role>.md` 与 `skills/<skill>/SKILL.md`（`cover/value/topic` 走 `S1 -> S2 -> S3 -> P1 -> P2`；`video` 走 `S1 -> S2 -> S3 -> V1 -> V2 -> V3`；局改/评稿/提示词走 `edit/audit/prompt`）。
   - 每回合开头标出一行进度摘要，例如：`封面 · 第 1 轮 · P1 美术指导 · 等选稿｜已定 S1-A、S2-C、S3-B`。
3. **调用原生增强能力**：
   - **P1/P2 视觉盲看与合成**：确认 P1 分析后，仅用无身份辅助元素生成 3 张独立 9:16 小稿，并运行本地 `tools/visual_proof.py` 输出 160px 黑白轮廓盲看板与 360px 实读板；P2 合成使用 `tools/raster.py` 保护原信关键行，并用 `tools/qr_verify.py` 核验二维码静区与解码（缺解码库时诚实报 `UNTESTED_DECODER_MISSING`）。
   - **V1–V3 短视频**：按 `platform/VIDEO_PIPELINE_V8.md` 推进，结合 `gemini-omni-flash-api`（仅无身份 B-roll）与 `tools/video_roughcut.py` 校验等长竖屏节奏片与首尾脱敏帧。
   - **独立 QA 审校（写审分离）**：待审稿完成后，按 `platform/QA_SUBAGENT_PROTOCOL.md` 调用只读 `research` 子代理加载 `agents/review.md` 与 `skills/finish-review/SKILL.md` 独立验收，再交用户确认接收。
4. **Google Drive `Lingyu-Vault/` 私有资产与成品备份**：
   - 使用 `gdrive` CLI 读写 `Google Drive/Lingyu-Vault/`（`00_BRAND_ASSETS` / `01_ACTIVE_CASES` / `02_DELIVERABLES` / `03_QA_AND_EVIDENCE` / `04_HANDOFFS` / `05_SYSTEM_BACKUPS`）。
   - 写入前核验仅所有者权限，写入后必须执行回读与 SHA-256 校验；与 Gemini Gem 换端续接时同步标准《交接卡》至 `04_HANDOFFS/`。
