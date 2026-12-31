# 领域国际教育 · 图片与短视频创作工作室 8.0-next（Antigravity + Gemini 双端版）

本仓库（`anstongao/lingyu-creativestudio-next`）Fork 自 `leadingtoplondon/lingyu-creative-studio`，已同步至 **`7.1.0` 基线**（commit `f170bdecae4a8e753f48b4db8694d99888e846e0`），并在 `v8/antigravity-gemini` 分支升级为 **Antigravity + Gemini 双端统一驱动**的多媒体创作平台。

> **核心原则不变**：每到一个创作角色，先请委托人确认分析判断，再展示 A/B/C 三件可比实物由委托人亲选。新任务一律从 S1 分析开始。所有私密原件、品牌原码与验收成品均保存在 Google Drive `Lingyu-Vault/`，**绝不进入 GitHub**。

## 双端启动方式（共享同一 GitHub 角色与技能库）

| 使用平台 | 启动方式 | 读取入口 |
|---|---|---|
| **Antigravity** | 对话输入 `/lingyu-boot`（读取本机 `~/.gemini/config/skills/lingyu-boot/SKILL.md`） | 通过 `github-anstongao` MCP 读取 `GEMINI.md`、`routes.json`、`agents/`、`skills/`，自动联动生图、盲看脚本、独立 QA 子代理与 `gdrive` 备份 |
| **Gemini（Gem / AI Studio）** | 复制 [AI_STUDIO_SYSTEM_PROMPT.md](AI_STUDIO_SYSTEM_PROMPT.md) 作为 Gem 系统指令 | 遵循完全一致的 7.2/8.0 双停顿门禁与 18 项方法，通过标准《交接卡》与 Antigravity 无缝接力 |

## 8.0-next 五项核心增强

1. **双端统一启动层**：`GEMINI.md` + `AI_STUDIO_SYSTEM_PROMPT.md` + 本机 `/lingyu-boot` + `platform/UPSTREAM_LOCK.json`。
2. **P1/P2 视觉盲看与精确合成**：新增 `tools/visual_proof.py`（自动生成 160px 黑白盲看、360px 手机实读与三稿并排对比板）与 `tools/qr_verify.py`（二维码静区与解码实测），延续 `tools/raster.py` 无损三层 RGBA 入袋合成。
3. **V1–V3 短视频工作流**：新增 `platform/VIDEO_PIPELINE_V8.md` 与 `tools/video_roughcut.py`（等长 9:16 节奏片校验、静音字幕抽帧与逐帧脱敏检查）。
4. **真正隔离的 QA 独立审校**：新增 `platform/QA_SUBAGENT_PROTOCOL.md`，在 Antigravity 中通过只读子代理执行 `agents/review.md` + `finish-review` 写审分离验收。
5. **Google Drive `Lingyu-Vault/` 私有资产与成品备份库**：详见 [STORAGE_POLICY_DRIVE.md](STORAGE_POLICY_DRIVE.md)。

## 完整规格与基线文档

- 架构与增强规格：[docs/SPEC.md](docs/SPEC.md)
- 7.1 验收合同：[docs/contract71.md](docs/contract71.md)
- 角色路由表：[routes.json](routes.json)（10 个角色 `agents/` + 18 项方法 `skills/`）
- 存储与隐私红线：[STORAGE_POLICY_DRIVE.md](STORAGE_POLICY_DRIVE.md)
