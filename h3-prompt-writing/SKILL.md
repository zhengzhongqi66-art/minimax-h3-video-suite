---
name: h3-prompt-writing
description: 为 MiniMax H3 视频工坊决定单条、同项目续接或独立多组，编写、修改和检查提示词。负责素材分工、帧秒配时、续接、对白、口音及按需导演（文戏、表演、分镜、第一人称、动作、舞蹈与声线）。不用于 Viggle Remake 专用编辑。
---

# MiniMax H3 视频工坊提示词

指定 Viggle Remake 只走[专线](../viggle-remake-prompt/SKILL.md)。普通 H3 不改节点、不上传、不提交生成。沿用已核实的交接，不重复反推、提问或规划。

## 先定本次交付

- 直接收到新片还原、借鉴再创作、反推换商品或成片对照，先走[视频反推](../minimax-h3-video-reverse/SKILL.md)；明确把源表演迁到目标主体才直接做[迁移核看](../minimax-h3-video-reverse/references/motion-transfer.md)，不强制复述剧情。只分析就停，纯文字修订不重看。
- 成稿或规划工坊片段前，按[统一交付决策](references/delivery-mode.md)定**单条／同项目续接／独立多组**，直接调用也执行。已定或仅局改就沿用。长内容等有实质选择时，给建议并等答复；需确认内容就同轮分问。只要计划就止于计划。
- 需新编内容（如真人带货）且尚未设计，直接查[创作方法](../minimax-h3-video-suite/references/creative/index.md)，不回调总入口。尊重定稿和商品事实，不虚构卖点。

## 交付与配时

- 默认复制块外先列**时长、实际帧数、引导帧、图片／视频／音频参考及用途、声音模式**，无则写“无”，给定画幅照列。区分建议、已设与实测。默认英文正文，多段或独立多组另附完整中文审阅版；指定语言或只要正文时从其要求。
- 单条一个完整块，多镜不等于多段。多段按动作、完整语义和原音安排接缝，一次交全所求范围。逐段独立成块，镜号重排，重述必要身份、服装、场景、位置、视线、持物与声音，不设公共提示词。续接从实际末态开始，引导区不重演；断开时重建初态。合并重排去重；局改给完整替换段，查相邻接缝，不改无关段。续接已出错查[影响范围](../minimax-h3-video-reverse/references/result-repair.md#修改交付)。
- 24fps，每项目首段引导 0，后段通常 22 帧，已有值含 0 优先。先辨填写时长与净新增目标。多段、独立多组或换算查[工坊配时](references/workbench.md)，可用 Python 时用 `scripts/workbench_timing.py` 复算。默认块外标明方式，分段时逐项目列填写值、引导、净新增和累计；沿用指定或界面单位，秒模式附帧数，无线索并列。按帧求和再换秒。

## 本段输入决定格式

先按[生成输入](references/reference-roles.md)区分核看与入模。反推、对标、换商品默认图文重建；非显式视频参考、非动作迁移不接视频。原片有声不等于锁音或音色参考。

明确要求高保真实拍、精修材质或结构、跨镜外观一致，或要修复视觉失真时，按[成品质感增强](references/reference-roles.md#成品质感增强)检查关键镜头。精修不等于加图；普通反推、快速试跑或仅改文案不默认走此流程。

每段按实际槽位编号，**最多 9 图、3 视频、3 音频，全片可超过**。同类从 1 起，逐字段核对 `<Picture 1>`、`<Video 1>`、`<Audio 1>`。分析材料不占槽。可编辑视频按最长 15 秒拆槽，不据此限制生成段长；长参考、外接组或临界值查[容量](references/workbench.md)。

- 无参考：[基础写法](references/base-en.txt) §2.2、§4。依次 integrated_multimodal_description、overall_soundscape、non_diegetic_music。首镜标记后建立风格与构图。
- 有参考：[参考写法](references/ref-en.txt)对应小节。依次 subject_definitions、summary、retention_analysis、detailed_description、overall_soundscape、non_diegetic_music。主描述先立风格再列首镜。分清每份素材管什么、何时生效，首次入镜以相应标签写位置和动作。身份图不自动作首帧。多参考、局部借用或替换查[素材职责](references/reference-roles.md)。
- 工坊规则优先于范例。启用 T8 查[原稿与实际送模稿](references/workbench.md#提示词优化)；明确只要优化前原稿则不套成稿模板，逐段给素材职责、动作、获准生成的原话和声音，不冒充优化结果。
- 电商、换参考、物品数量与排列、持物承重、食材状态或密集口播，查[物品与口播连续性](references/prop-and-speech-continuity.md)对应小节。去叠字同步清理后期说明，不误删指定印刷。

## 从事件到镜头

- 只补获准内容，不擅改事件、机位、原话和结局。用可见或可听的证据写变化，不加心理解说。先后不等于紧接，起动不等于完成；有依赖才写触发点、什么仍持续、何时改变及如何衔接。指定保持要写到何时；允许无反应、静止和未完动作收尾。
- 保留指定时点。镜内动作按事件衔接，必要时句内写段内秒数。首镜 `[Shot 1]` 无切镜时间戳；只在真实换镜写 `[Shot N] At MM:SS.mmm, ...`，大于零、严格递增且早于段末。时间码引导时序，不承诺逐帧命中。容量冲突先说明，不擅删或加速。

## 按需导演

只选主项，跨职责补读必要小节。普通展示、纯复刻或换词不额外创作。专项不另定格式、配时、声轨或素材槽。

- 关系、信息差与对白如何推动行动 → [文戏调度](references/directing/dialogue-direction.md)
- 情绪泄露、克制与释放、当句演法 → [人物表演](references/directing/performance.md)
- 编舞、对拍、队形、局改与续舞 → [舞蹈编排](references/directing/dance-direction.md)
- 继承动作、发力、追逐与交锋 → [动作调度](references/directing/action-direction.md)
- 视线、构图、切点、跟拍与遮挡 → [镜头设计](references/directing/shot-design.md)
- 眼位归属、观看者参与与选择 → [第一人称互动](references/directing/pov-direction.md)
- 角色音色、多人分配、跨镜发声与容量 → [角色声线](references/directing/character-voice.md)

## 声音和最后复核

- 按[声音处理](references/audio-modes.md)区分输出模式与段内音频用途。锁音核覆盖，不擅裁音变速；静音用工坊开关。两者都不写台词、歌词、发音标签或 `<d>`。借节奏不自动开口。
- 只给对标视频，默认按所需范围原词重说，按[对标口播](references/audio-modes.md#对标口播)核对例外。生成对白逐句写全，按净时长留收声余量，普通话示例 `(S1) says: <d>[Chinese] 原话</d>`。旁白先分清谁发声、谁只出镜。按人选[方言或口音](references/dialect-and-accent.md)，不因移除音频参考改口音。各版中文台词与朗读稿按指定或实际读法写数字（49块9 → 四十九块九），不改参数、编号与画内字。
- 生成对白时在声音字段限定只读 `<d>` 内原话，念完即止，不报幕、不念说明或编号。无对白不补话。误读须核听。
- 逐版对照用户原要求：对象及部位、方向、色彩、数量、否定条件、指定文字、原话、次序、时点、衔接和终态。在实际正文逐块找证据；规划转成动作与回应，不带 Counts 等规划标题、路径、抽帧名、证据 ID、哈希、确认状态或制作批次，summary 同样检查。另要规划放块外。
- 聊天人工复核；单份纯正文可用 `python -X utf8 scripts/check_prompt_leaks.py prompt.txt --frames 实际帧数` 查残留和切点；已知引导加 `--guide 引导帧`，按段用已定输入表传 `--slots 图数 视频数 音频数`（零也填，不能从成稿倒推）。0 未命中，1 需复核，2 输入无效。不判语义或接线，未验成片不称命中。
