# Lingyu-Vault · Google Drive 存储、隐私与备份规范

本规范定义 **领域国际教育 · 创作工作室 8.0-next** 在 Google Drive 上的私有资产、单案过程文件与验收成品存储标准，确保 **GitHub 零隐私污染** 且 **Antigravity 与 Gemini 跨端可续接**。

## 1. 标准目录结构（`Google Drive/Lingyu-Vault/`）

| 目录 | 用途 | 允许存放内容 | 严禁入 GitHub |
|---|---|---|---|
| `00_BRAND_ASSETS/` | 品牌母版资产 | 领域国际教育原 Logo、两枚带标签原码（及对应跳转 URL 核验表）、标准字体/配色卡 | 是 |
| `01_ACTIVE_CASES/` | 在制单案工作区 | 按 `YYYYMMDD_<CaseID>_<School>/` 分目录，存放脱敏后 Offer 扁平副本、P1/P2 小稿与合成中间层 | 是 |
| `02_DELIVERABLES/` | 已验收成品库 | 经委托人明确回复“接收”的 2160×3840 海报定稿（PNG/JPG）、短视频成片（MP4/无字版/字幕/分轨） | 是 |
| `03_QA_AND_EVIDENCE/` | 审校与证据包 | 160px 盲看图、360px 实读图、二维码解码报告、QS/课程/岗位官网核验截图与独立 QA 报告 | 是 |
| `04_HANDOFFS/` | 跨端交接卡 | Antigravity 与 Gemini 切换时保存的结构化进度卡（已锁 S1–P2/V3 选项、用户原话、缺件表） | 是 |
| `05_SYSTEM_BACKUPS/` | 系统灾备快照 | 仓库代码快照、技能配置备份与校验清单 | 按需 |

## 2. 写入与安全红线

1. **仅所有者权限（Owner-Only ACL）**：
   - 上传前先检查目标目录权限（`gdrive readonly permissions <FOLDER_ID>`），确保不存在 `anyone` 或未经授权的外部协作者。
   - 未经用户明确指令，**严禁**执行 `gdrive mutate share --type anyone` 或删除操作（`trash` / `empty-trash`）。
2. **上传后强制回读与 SHA-256 校验**：
   - 每次通过 `gdrive mutate upload` 上传成品或证据包后，必须执行 `gdrive readonly info <FILE_ID>` 核对文件名、大小与存在性，并在本地记录 SHA-256 摘要（与 Drive 端校验值比对一致后才可报 `PERSISTED & VERIFIED`）。
3. **严禁原始未脱敏 Offer 进入生图或公开工具**：
   - 原始 Offer 仅在受控本地/私有目录完成不可逆扁平脱敏后，脱敏副本才可进入 `01_ACTIVE_CASES/` 供 P2 合成使用。
