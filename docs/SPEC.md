# Lingyu Creative Studio 8.0-next · 架构与增强规格说明书 (SPEC)

## 1. 背景与目标
将 `leadingtoplondon/lingyu-creative-studio` (`7.1.0`, commit `f170bdecae4a8e753f48b4db8694d99888e846e0`) 升级为 **Antigravity + Gemini 双端统一驱动**的多媒体创作工作室，保留原版 10 个角色、18 项方法、7 条业务路由与「单角色双停顿门禁」，同时落地 5 项核心增强能力。

## 2. 仓库与存储职责切分（Single Source of Truth）
- **GitHub (`anstongao/lingyu-creativestudio-next`, 分支 `v8/antigravity-gemini`)**：
  - 存放角色手册（`agents/`）、18 项方法（`skills/`）、路由配置（`routes.json`）、双端启动规范（`GEMINI.md`、`AI_STUDIO_SYSTEM_PROMPT.md`、`platform/`）以及本地确定性校验脚本（`tools/`）。
  - **严禁存放**：学生个人资料、Offer 原信、品牌原 Logo、两枚原码、验收成品、私密联系方式。
- **Google Drive (`Lingyu-Vault/`)**：
  - 存放所有业务私有资产与产成品，仅所有者可读写，支持 Antigravity 与 Gemini 跨端断点续接。

## 3. 五项核心增强模块规格

### 增强 1：双端统一启动层（Antigravity + Gemini）
- **Antigravity**：通过本机 `/lingyu-boot`（`~/.gemini/config/skills/lingyu-boot/SKILL.md`）按 `github-anstongao` MCP 远程读取 `anstongao/lingyu-creativestudio-next` 的 `v8/antigravity-gemini` 分支。
- **Gemini（Gem / AI Studio / Gemini CLI）**：使用仓库内 `AI_STUDIO_SYSTEM_PROMPT.md` 作为启动指令，执行完全一致的 7.2 纯对话双停顿门禁与角色方法。
- **跨端状态卡**：每轮结尾输出一行标准进度摘要，并可同步至 `Lingyu-Vault/04_HANDOFFS/` 实现换端续接。

### 增强 2：P1/P2 原生视觉盲看、精确合成与双码实测
- **P1 视觉盲看工具（`tools/visual_proof.py`）**：
  - 接收 3 张独立 9:16 小稿（由 Antigravity `image-generator` 或 Gemini 生图产生，仅含无身份辅助视觉）。
  - 自动生成：① 160px 宽灰度轮廓盲看图（`blind_160_gray.png`）；② 360px 宽手机实读缩图（`read_360.png`）；③ 三稿并排对比板（`compare_board.png`）与明暗/重心差异报告 JSON。
- **P2 精确合成与二维码实测（`tools/raster.py` + `tools/qr_verify.py`）**：
  - 延续 `tools/raster.py` 的无损三层 RGBA 合成与保护行校验。
  - 新增 `tools/qr_verify.py`：检测海报/原码文件的静区（Quiet Zone）、对比度与目标尺寸，并在本机存在解码器（`cv2` / `pyzbar` / `zbarimg`）时实测解码 URL；若本机缺少解码库，如实标注 `untested_decoder_missing`，绝不谎称扫码通过。

### 增强 3：V1–V3 短视频原生工作流（`platform/VIDEO_PIPELINE_V8.md` + `tools/video_roughcut.py`）
- **V1/V2**：结合 Gemini 视频生成能力（`gemini-omni-flash-api` / Veo）生成无身份 B-roll 辅助片段；严格禁止克隆或模拟真实学生/老师语音。
- **V3 剪辑指导工具（`tools/video_roughcut.py`）**：
  - 封装 `ffmpeg` / `ffprobe` 校验三条等长低清竖屏节奏片（时长一致性、9:16 画幅、静音字幕抽帧、首帧/转场帧/末帧导出用于逐帧脱敏复查）。
  - 若运行环境未安装 `ffmpeg`，脚本明确返回 `ENVIRONMENT_MISSING_FFMPEG` 与安装指引，严禁伪造检查通过。

### 增强 4：隔离上下文的独立 QA 审校子代理（`platform/QA_SUBAGENT_PROTOCOL.md`）
- 在 Antigravity 中，制作待审稿完成后，主创通过 `invoke_subagent`（`TypeName: research` 只读沙箱）拉起独立 QA 审校子代理。
- 审校子代理仅读取 `agents/review.md`、`skills/finish-review/SKILL.md`、原始委托摘要、用户锁定记录和成品文件，逐项输出 `PASS / REJECT / UNTESTED` 与退回角色，杜绝同一上下文“自审自过”。

### 增强 5：Google Drive `Lingyu-Vault/` 私有资产与成品备份库（`STORAGE_POLICY_DRIVE.md`）
- 标准 6 目录：`00_BRAND_ASSETS`、`01_ACTIVE_CASES`、`02_DELIVERABLES`、`03_QA_AND_EVIDENCE`、`04_HANDOFFS`、`05_SYSTEM_BACKUPS`。
- 所有写入执行「权限核验（仅所有者）→ 上传 → 回读元数据 + SHA-256 校验」。

## 4. 验收标准
1. 原有 `7.1.0` 的 10 个 `agents/`、18 个 `skills/`、`routes.json` 完整存在且校验通过。
2. 新增脚本 `tools/visual_proof.py`、`tools/qr_verify.py`、`tools/video_roughcut.py` 均通过离线单元测试（`tests/test_v8_tools.py`）。
3. 本机 `/lingyu-boot` 已安装并可被 Antigravity 识别。
4. Google Drive `Lingyu-Vault/` 及 6 个子目录已创建并通过只读回查确认仅所有者权限。
