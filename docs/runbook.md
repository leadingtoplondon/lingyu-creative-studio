# 本地交接手册 · 7.0

对话使用者可只用同版项目指令。需要可重复执行的记录时才使用下列工具。程序不会生成创意、上传或发送文件，创作者负责完成内容并实际展示。审批文件只能取自用户本人。不得代填用户回执。所有演示、自动测试与正式任务隔离。

## 1　环境和模拟开单

Python 3.9+，本地 SQLite，海报核查不要求其他 Python 包。视频核查需要 PATH 上的 ffprobe。完整视频测试还需要 ffmpeg。可选 Node 18+ 做离线交互逻辑测试。从仓库根目录运行。用隔离目录保管订单与已脱敏素材，目录名和 job 用无身份编号。此例不要放任何个人材料。

```sh
python3 -B tools/studio.py start ../case-01/job.sqlite examples/start.json
python3 -B tools/studio.py guide ../case-01/job.sqlite
python3 -B tools/studio.py form ../case-01/job.sqlite > ../case-01/01.json
```

在 01.json 中只将 data 的四个字段填为实际分析。可参考 examples/analysis.json。保留生成的票据、角色和操作。示例只供认识界面。下列命令提交分析，导出仅含分析的离线审阅页。

```sh
python3 -B tools/studio.py send ../case-01/job.sqlite ../case-01/01.json
python3 -B tools/studio.py card ../case-01/job.sqlite ../case-01/01-review.html
python3 -B tools/studio.py status ../case-01/job.sqlite
```

到此应显示 await_analysis_confirmation。等待。实际展示后才可将用户下载并交还的 reply-*.json 交给 send。若按真实聊天文字登记，使用当轮 form 生成空表，准确录入用户原话，回看对话确认确为本人，不得用生成内容模拟授权。turn 是递增事件序号。每次受理后 ticket 更新，旧表不能再提交。审阅页仅生成下载，离线后不会自动入库。

## 2　轮次与审阅

后续重复 **status → guide → form → 填写本环节交付 → send**。guide 只在分析、提案或审校阶段读取当前方法和已锁内容。在等待时用 card 生成一次性审阅页。连续展示同一版本可复用同一页，不能用新内容覆盖旧文件。表单的回复作用域通过 ticket 和 display_id 绑定。

|阶段|有效动作|下一步|
|---|---|---|
|analyse|只交 judgement、basis、risk、question|等用户确认分析|
|await_analysis_confirmation|后续单独回复“确认分析”或“确认判断”|propose，仍是同一角色|
|propose|按表单给足三案与各项贡献，必要时附实际文件|等用户选案|
|await_user_selection|“选 A”“第二张”“按 C 做”等单选|下一角色只做分析，最后一位进入制作单|
|paused|“选 B，先别做”会暂停。“恢复推进”才继续|保留原选择|
|production|核准文案、引用、权利与制作计划|proof，返回本版制作单|
|proof|绑定 production_id 与实际成稿的相对路径|review|
|review|每项填 pass 及真实证据，明确自检或独立审校|await_acceptance|
|await_acceptance|验收通过或接收本版|accepted，始终不发布|

更换学校、专业、学生、页别应新建订单。新任务上下文参照 examples/start.json，video 另加整数 seconds。含招聘核查用 careers=true，视频含原信用 letter=true。原始证据变动要更新 evidence_ids、source_version，权利和素材用 rights_version、asset_version。程序不会自行发现远程网页改变。brand_version 仅用于署名层变动。

每项贡献如实填写 input、change、result、check。能拿出结果才将 status 设为 demonstrated。未验证不可勾选。工具只检查记录和指定媒体文件，不能判定方法真被执行过。若本轮无需额外生图，image-brief 交原片替代、试裁结果与核验。P2 的原件项在提案时给无身份打样和检查计划，最终 QA 必须另核原件。

## 3　文件与角色差异

- S1 交三种角度的依据和舍弃项，S2 填观察位置与主轮廓，S3 的 copy 逐行存数组。校名、榜单及原信对齐人工核准，不交身份证明给生成器。
- P1 交三份同尺寸、至少 144 像素宽的完整 9∶16 PNG 或独立静态 SVG，centres 填标题、场景、证据三个重心的百分坐标，例如 [[25,14],[62,36],[50,74]]。每两稿至少两处移动达到画幅百分坐标的 12 个单位。这是本版试排筛选值，仅用于提醒检查。仍须肉眼比较真实轮廓、遮挡、光向与断行。三联板只供对照。
- P2 固定 variable，给三份同尺寸局部样，短边至少 96 像素，不可拿 P1 原图重复充数。已批准的上游样稿必须保留。V1 的三个分镜各 3–5 格，时间连续，首尾从 0 到秒数。V2 给等长同采样率与通道数的 PCM WAV，V3 给同长度同规格的竖屏 MP4 片段，至少 144 宽且含声轨。不能用文字或目录替代实物。
- 文件路径相对于 .sqlite 所在目录，单个文件上限 80 MB。请只使用本地可信、已脱敏、无外链的文件。初检看格式和摘要，实际解码、画质与内容另核。浏览器打不开媒体时改用兼容编码重新展示，不能沿用旧票据。
- 制作单保留 S3 逐字文案。正式版另层拼入获准私有字段。真实姓名、地址、原码和电话不进生图指令。排名核实须带 rank_source、rank_scope。岗位选择 listings 或 fortune 须给 job_sources，后者另填 fortune_source 与 group_link。单用方向写 directions。内页需 source_note。
- 正式输出为 9∶16 PNG 或带声轨的竖屏 MP4，宽至少 1080。建议原件中下部合成。生产阶段的素材指令仅交无身份、获授权辅助层。实测双码去向、手机阅读、静音、首末帧和过渡帧。成品验收页包含实际成稿，不得公开分享。

## 4　查记录、退回与恢复

```sh
python3 -B tools/studio.py history ../case-01/job.sqlite
python3 -B tools/studio.py evidence ../case-01/job.sqlite
python3 -B tools/studio.py back ../case-01/job.sqlite > ../case-01/return.json
```

back 只生成空退回表。填 reason 与 target 后用 send。目标只能是当前或此前已到达的角色。新一轮从该角色分析开始，保留上游。QA 重交文件，MASTER 重核制作单。变更基础资料时在退回表附完整新 context，单改署名版本可退 P2 或 V3，其余变更从 S1 重新核准。样稿损坏或被替换，仍可用 back 退到相应角色。恢复时连同原文件、版本与本地数据库一并恢复。不要更改数据库。用户交付给你的原始回执独立存放。

## 5　合成与局改

```sh
python3 -B tools/studio.py press ../case-01/job.sqlite ../case-01/press-01.html
```

只在封面进入 proof 时可签发本次合成台。用浏览器打开该本地文件，载入不透明底图、原尺寸扁平脱敏信件、带透明通道的同尺寸前景。检查纸张保护行和底边遮挡。侧翼、光影、双码可用性仍需人工检查。导出的 PNG 是待审件，提交时要匹配本版制作单。仓库的 tools/press.html 默认只开局改。黑白遮罩的白色可改、黑色受保护。无损母版上逐像素核对。离线合成台不能撤回已经保存的文件，改稿后停用旧副本。

## 6　从海报转视频

原单已验收，同一创意、同一事实、同一授权范围且获准做视频时，先展示需要复用的 S1、S2、S3 和时长。请用户明确确认。若涉及新证据、新口播或授权范围改变，重新走 video 的共享角色。绝不跨个案沿用个人素材。下列为待填表结构，reply 必须来自后续真实回复“确认复用共同三项到本次视频”，turn 须晚于原单记录。

```json
{"by":"user","ticket":"","turn":0,"job":"","seconds":15,"rights_evidence":"","reply":""}
```

```sh
python3 -B tools/studio.py reuse-video ../case-01/job.sqlite ../clip-01/job.sqlite ../case-01/permission.json
```

仅带入原单三项获选内容和引用，直接从 V1 分析开始。复用封面时默认保留原信核验要求。P1、P2、原件和码不会复制。中途断电导致一次性许可已消耗而新单未完成时，保留故障现场重新确认。已分叉的订单各自独立，源头撤回授权应暂停所有相关单并复核。

## 7　边界

邮件、发帖、自动同步、真实身份校验、云端渲染均不在本工具权限内。数据库、审阅页和审校证据含工作内容，按敏感材料隔离。SQLite 历史摘要用于检测意外变动，不能替代受控的用户身份系统。退出码 0 表示命令处理成功，**查看 stage 才能判断是否等待**。退出码 2 表示拒绝或错误。旧稿 check 输出仅作结构参考，不能解锁 V7。
