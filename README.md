# 领域国际教育 · 创作工作室 7.0

**每到一个创作角色，先让委托人确认判断，再请委托人从三案中选一个。** 新任务从 S1 分析开始。分析、提案、选择、制作、审校和验收各有独立记录。本仓库不保存个案资料。

## 三个入口

- 想看流程，下载 [离线演练](examples/walkthrough.html) 后用浏览器打开。从 S1 走到 S2，能试三条不同的交接与退回。演练没有任何审批效力。
- 用对话创作，使用同版独立项目指令，按 [主创](agents/studio-director.md) 和 [路线](routes.json) 逐步只读。个人称谓、联系方式与原件放在私有项目。缺旧资料也能用。仅靠对话无法从程序上拦截另行调用。
- 严格检查交接，见 [本地运行手册](docs/runbook.md)。Python 工具维护独立订单和版本，给出当轮表单、实际可看的审阅页和技能结果。不主动连接网络、付费生成、发帖或写回仓库。

## 启用哪些角色

|分工|在分析确认后比较什么|适用任务|
|---|---|---|
|[S1 选题策划](agents/strategy.md)|传播重点|cover / value / topic / video|
|[S2 创意总监](agents/creative.md)|故事机制|cover / value / topic / video|
|[S3 文案编辑](agents/copy.md)|双语文案|cover / value / topic / video|
|[P1 美术指导](agents/art.md)|独立构图小样|cover / value / topic|
|[P2 版式与合成](agents/print.md)|局部打样|cover / value / topic|
|[V1 分镜导演](agents/storyboard.md)|带秒数的分镜|video|
|[V2 声音指导](agents/audio.md)|等长试听|video|
|[V3 剪辑指导](agents/cut.md)|等长低清片段|video|

最后交给 [审校](agents/review.md)。未测项或硬错误不能被平均。独立新海报含 10 次创作决定，新短片 12 次，显式授权沿用前三项后新增 6 次。成品验收和返修另计。若只核稿、只写提示词、只修确定位置，用 audit、prompt、edit 处理，无须创建完整生产单。

## 18 项方法与可复查结果

|方法|主要使用者|应给出的结果|怎么看|
|---|---|---|---|
|[brief-strategy](skills/brief-strategy/SKILL.md)|S1|读者的下一步与三种切入|删除一句空话，记录读者还应记住哪件事|
|[evidence-desk](skills/evidence-desk/SKILL.md)|S1|主张、页码或原始网址、年份、主体、限定和禁用词|挑一句逆查，原信不离开私有区|
|[value-careers](skills/value-careers/SKILL.md)|S1|一项训练对应一件作品和真实岗位任务|检查有效期及主体，不把公开招聘写成邀请|
|[campus-identity](skills/campus-identity/SKILL.md)|S2|校景的识别点、动作点和留字位|换校后说明哪一处空间必须重构|
|[discipline-story](skills/discipline-story/SKILL.md)|S2|专业判断、动作、结果、会误导人的说法|遮住专业名，能指出正在做的决定|
|[concept-lab](skills/concept-lab/SKILL.md)|S2|三案各自的视点、轮廓、作用和风险|去掉装饰仍有可见区别|
|[series-topic](skills/series-topic/SKILL.md)|S2|本页与同系列已确认作品的共性和新增问题|单页能独立读懂且不复述封面|
|[editorial-copy](skills/editorial-copy/SKILL.md)|S3|获准上版的逐行双语文案与可删项|逐词核验学位、校区、条件和并列信息|
|[key-art](skills/key-art/SKILL.md)|P1|三张独立构图、光向、层叠关系及重心|160 宽看轮廓，360 宽看主次|
|[image-brief](skills/image-brief/SKILL.md)|P1|辅助层的必要性、边界与试合结果|无须生成时写明原片替代和裁切试验，禁止虚报调用|
|[type-rank](skills/type-rank/SKILL.md)|P2|一位与三位数字或最长双语标题试排|缩图检查误读与溢出，无排名改验长标题|
|[letter-press](skills/letter-press/SKILL.md)|P2|无身份的入袋样、遮挡顺序和原件检查计划|制作后另验真信保护区与两码去向|
|[script-beats](skills/script-beats/SKILL.md)|V1|按秒分镜和屏幕字|累计时长、朗读与片尾停留|
|[shot-continuity](skills/shot-continuity/SKILL.md)|V1|逐镜入出画与衔接点|两两对读首尾帧|
|[sound-direction](skills/sound-direction/SKILL.md)|V2|等长试听、音源与替换点|验证可播放、静音理解及权利|
|[roughcut-review](skills/roughcut-review/SKILL.md)|V3|等长节奏片、变化点和风险|静音、暂停与逐帧复核|
|[surgical-revision](skills/surgical-revision/SKILL.md)|局改|基线、授权区域、保护区域和差异|复测无损母版锁区|
|[finish-review](skills/finish-review/SKILL.md)|审校|每项结论、文件摘要、问题位置及退回角色|缺证据一律待测，独立审校与作者自检分列|

## 版本边界

V6.1 的三张构图与选稿检查保留在旧单验算工具里。进入 V7 工作流要用 start。旧版 init、check 不产生新单许可。过去的 [研究笔记](docs/research.md)、[三稿样例](examples/board.html) 和 [练习](examples/campaigns.md) 仅供复盘，里面的名次、课程、标题和选择均不可直接带入新单。验收可看 [合同](docs/contract.md) 和 [验证范围](docs/validation.md)。

7.0 是本地可检查的角色流程。托管审批、身份鉴别、多人协同、媒体生成服务、云端渲染和跨项目自动同步均未部署。程序只记录经过本工具的交接，不能控制另开的聊天、手工导图或其他工具。
