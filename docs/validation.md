# 7.1 验证范围

基于 [验收合同](contract71.md)，对真实本机 HTTP 入口与匿名技术样本做功能回归。运行 `python3 -B -m unittest discover -s tests -v`。完整运行需要可用的 ffmpeg、ffprobe 和 Node。无相关依赖时以实际跳过项为准。只把本轮真实日志当作结果。

|合同|主要测试（tests/test_station.py）|仍须判断|
|---|---|---|
|D1 逐步交付|only_current_methods、older_response、cli_cannot_write、demo_separated|文字有无跑题和事实错误|
|D2 两个决定|stale_display、no_selection_on_missing_preview、three_drawings|是否由本人真实查看并按意愿选择，三稿区别是否有价值|
|D3 制作单|no_early_work、only_one_auxiliary、order_changed、rewind_invalidates、cover_protection|素材是否授权、是否符合选稿、视觉入袋是否自然|
|D4 审校与导出|http_cover、cover_review_and_acceptance、mutated_accepted、info_pages|原件、中文、隐私、来源、扫码、人审有效性|
|D5 恢复|stale_display_and_restart、older_response、order_changed|实际使用环境备份恢复与多设备隔离|
|D6 复用|parent_revoked、media_handoff|视频与音源许可、逐帧检查及真实试播|
|D7 隔离|header_checks、http_cover、demo_separated|已下载文件、安全保管、设备环境|

保留原有 tests/test_studio.py 与 tests/test_flow.py 的 65 项场景。其中旧式独立合成页的预期已改为始终拒发。新增 19 项测试，合计 84 项。测试中的媒体是色块、合成波形和技术样本，结果不代表录取宣传业务验收。页面脚本语法和原有像素算法可分开检查，HTTP 测试不代替浏览器实测。

## 首次实机验证

1. 先体验匿名第一轮，尝试暂停、刷新、恢复和退回。没有本人确认时不得显示选案入口。
2. 新建匿名任务，下载分析文件，导入模型返回的结果。若模型附了整页成品，退回重交。用上轮文件导入下一步应失败。
3. P1 打开三张小图，先盲看再回到原色，实际挑选一幅。用该小样检验 P2 是否真的只改变一个局部。用手机比对 160 与 360 宽的层次。
4. 核对真凭据和授权后，在本机先用合成测试件检查错位、遮挡和退修。实单正式版本由委托人本人验收，不自动公开。
5. 有视频需求再校验音源、时长、节奏和原单撤回。只在手头有实测证据时报告通过。

## 保留原版

V7.0 原分支和原交付包单独保留。需要回看旧任务，请用原程序与该任务的独立备份。不要在不同版本间复制批准记录，也不要让旧版离线页处理新作。
