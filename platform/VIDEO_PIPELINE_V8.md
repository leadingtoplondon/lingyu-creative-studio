# 短视频原生制作工作流 V1–V3（8.0-next · Antigravity + Gemini）

本规范将 `lingyu-creative-studio` 7.1 的 `V1 分镜导演`、`V2 声音指导`、`V3 剪辑指导` 接入 Antigravity 与 Gemini 的多模态视频能力，并守住原版双停顿门禁与脱敏红线。

## 1. 准入前提
- 新短片默认从 `S1 → S2 → S3 → V1 → V2 → V3` 完整推进。
- 仅当同一项目、时效与授权有效，且用户**明确授权**复用已验收海报的 `S1–S3` 决定时，才可从 `V1` 分析起步。

## 2. 分阶段工具映射

| 阶段 | 角色与方法 | 工具与能力映射 | 硬性边界 |
|---|---|---|---|
| **V1 分镜导演** | `agents/storyboard.md` + `script-beats` + `shot-continuity` | 先确认节奏判断；再交 3 套同总时长（3–5 格）分镜表。确认选案后，可使用 `gemini-omni-flash-api` / Veo 生成**无身份 B-roll 辅助参考镜头**。 | 严禁生成或插值大学校印、真实学生人脸或录取信正文；严禁把静态海报简单平移缩放充当镜头。 |
| **V2 声音指导** | `agents/audio.md` + `sound-direction` | 先确认声音任务与静音可读性；再交 3 段等长、同对齐点的可播放试听（WAV/MP3），标明临时音源与授权音源。 | **严禁**克隆或模拟真实学生、家长或老师发言；无音频文件时必须停在缺件状态，不能用文字冒充试听。 |
| **V3 剪辑指导** | `agents/cut.md` + `roughcut-review` | 固定镜头、音轨与字幕，仅改一个剪辑节奏判断；调用 `tools/video_roughcut.py`（基于 `ffmpeg`/`ffprobe`）检查并产出 3 条等长低清竖屏（9:16）节奏片、静音检查帧与首尾/转场逐帧脱敏图。 | 若本机未安装 `ffmpeg`，工具返回 `ENVIRONMENT_MISSING_FFMPEG`，诚实停在分镜/缺样片状态，不得宣称已产出成片。 |

## 3. 交付物与 Google Drive 归档
验收通过后，以下文件统一备份至 `Google Drive/Lingyu-Vault/02_DELIVERABLES/<CaseID>_video/`：
1. 正式成片（9:16 MP4）；
2. 无字幕干净版（Clean Feed）；
3. 字幕文件（SRT）与分轨音频；
4. 镜头表、素材授权记录与 V3 逐帧脱敏自查/QA 审校报告（存入 `03_QA_AND_EVIDENCE/`）。
