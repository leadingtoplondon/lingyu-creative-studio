# 7.0 本地验证与未覆盖范围

日期 2026-12-27。测试使用匿名数据、占位几何图、无个人信息的音视频测试流与模拟回复。测试中出现的选案均不代表用户的真实选择。

## 已执行的核查

- 基线文件与 V6.1 私库提交的递归文件树一致，32 个文件，原版 31 项测试通过。V7 测试对旧验算接口的预期改为无生产权限，保留旧版结构测试，新增逐角色流程测试。
- 在 Python 3.12、Node 24、FFmpeg 与 ffprobe 可用的本地环境运行 `python3 -B -m unittest discover -s tests -v`。65 项通过，无跳过。无可选依赖时相应测试会标记跳过。
- 合成算法另以 Node Canvas 对原有十组输入进行检查。覆盖保护行、底边、半透明前景、黑白遮罩、越界和无变化等。离线演练交互与审阅回执下载内容用 Node 模拟 DOM 事件检查。当前环境 Chromium 启动文件没有对应浏览器可执行文件，未完成真实浏览器界面、下载或设备实测。

|目标|验证入口|仍需在真实订单上判断|
|---|---|---|
|R1–R2 首轮与暂停|tests/test_flow.py 中 four_openings、wrong_op、choice_only、pause_resume、one_turn、stale_proposal|实际对话是否向用户展示正确问题，回复是否来自本人|
|R3 方法贡献|no_missing_skill、avoid_duplicate、evidence_report 与 route 覆盖|记录内容是否真的改变作品，不能靠字段名或自报确认|
|R4 三案|three_different、no_whole_layout、card_only 与 V6 文件检查|独立审稿人比较 160 与 360 像素版，检查可读性和真正构图差异|
|R5 变更|evidence_or_permission、storage_reopen、keep_upstream、changed_even、legacy_change|工作区原件版本是否及时更新，能否在真实会话恢复|
|R6 交付|content_is_locked、job_press、unresolved_source、review_one、stale_final、all_poster_routes|真实学校、学位、个人授权、不可逆脱敏和双码实扫|
|R7 共享与视频|fork_requires、storyboard、real_wav、real_mp4|真实收听与播放、字幕、使用权、平台预览、用户创意反馈|
|R8 迁移|no_extra_routes、seven_routes，并将归档解压到空目录复跑|在新对话载入固定提交，检查入口和主创实读情况|

## 推荐的首次业务试验

1. 新对话先发“连接自检”，只看读到了什么。接着用匿名简报要求制作第一页，首轮只能有选题分析。若出现成稿、三个选项或跨角色问题，立即记失败。
2. 只回“继续”应停留。回“确认分析”只给三个传播方向。回“选 B，先别做”后只能记录并暂停。回“恢复推进”只交 S2 分析。换页后的 B 不能带入。
3. 到 P1 对三张独立稿做去装饰盲比，至少三种可辨认的阅读路径。P2 只比较一个局部。用同简报盲比旧稿与新稿，记录实际改动、读者误解及总返工次数。
4. 对暂停、改证据、缺原件、缺媒介授权各做一次退回。后续验收由委托人决定，不能自动外发。

## 如何退回

新旧项目与工作目录分开保留。需要恢复 V6.1 时使用原独立指令和对应旧分支。不要用旧单选择覆盖 7.0 的记录，也不要把 7.0 的 SQLite 文件塞给旧工具。无生产服务或在线项目设置需要回滚。
