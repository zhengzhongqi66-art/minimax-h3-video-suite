---
name: viggle-remake-prompt
description: 用于指定 Viggle Remake、RemakeConditioning 或沿用该工作流的原片换人、物体和背景编辑。独立完成24fps预处理、345帧窗口规划、源片取证、改绘帧与pins、六字段提示词及节点输入。仅要求普通 H3 换人跟动作时不选此技能；不负责渲染或安装。
---

# Viggle Remake · 视频编辑

已有 Remake 编辑任务或指定 RemakeConditioning 时独立成稿。源视频控制时间、动作和摄影；改绘图提供目标视觉。不是普通 H3 参考生成，不套用其素材槽、引导帧、声音模式或二次写词。按请求交分析、改稿或输入素材；不自动下载模型、提交渲染、安装或发布。中文沟通、英文生成正文，原台词、歌词和画内文字保持原语言。

## 定编辑范围

- 只问影响结果的缺口：改谁／什么、目标、保留范围、源区间、声音。意图明确无需再等整份报告确认。源片事实自己查，不让用户填写镜头清单。仅修订格式、已核实的局部内容时，不重做无关取证。
- 换一个或多个角色用 `swap`；增删物体、换装不换人、改环境／光照／风格用 `edit`。混合任务先确定主要操作，必要时分阶段，不假定叠加模式 LoRA 可用。
- 新片先按[需求与取证](references/reverse-intake.md)和[十例索引](references/examples.md)选最接近的 1～2 例，确定需要核查的事实；只取对应方法，不继承案例的排除项、图数、时刻或参数。

## 核源片，定目标

- 本地新源先按[预处理](references/preprocessing.md)用 FFmpeg 制作 24fps 副本，保留原片。核实硬切与首尾，连续检查关键动作、镜头、环境与声音。元数据、候选切点、抽帧联系表不等于看过或听过。看不清回查邻帧；仅有封面或重要缺口未解，只给缺口和标明未核实范围的草案。不能从现有画面还原隐藏原词。
- 核对源哈希、流和时间映射，复用已核区间，补看缺口。区分 observed、user_provided、inferred、unknown。换源、改裁切窗口、目标图、外观或对象对应时，只重核受影响的证据与映射、实际图序、窗口内 pins 和正文；同一任务也不沿用这些项的旧核对结果。不同任务不继承图号或 pins。
- 简表列源对象／时段 → 目标 Subject 与 Picture → 改动、保留、证据与缺口。多人交叉按初态、外观、动作角色追踪，不靠左右重认。核对支撑、手部接触、遮挡前后、反射和阴影；替换后写清实际轮廓、材质、位置和相互作用，移除后说明填补。不要把目标图当源片事实。

## 真实输入与窗口

1. 对照[节点契约](references/model-input.md)确认真实输入。每个窗口真实 N 帧（1～345），内部生成 G 为不小于 N 的最小合法值（90～345，17n+5）。只补尾，生成后取前 N 帧；若保留原声则同步取 N/24 秒。不减速、不丢尾。默认短边 480，进阶 736。长片沿用[原有分段与接缝规则](references/preprocessing.md#长于345帧的分段)，优先已核实的可用硬切，连续边界分别改绘前后真实帧，pin 为 N−1 和 0。
2. 默认 `native_tail_pad_trim_v1` 加载真实 N 帧，由适配图补至 G；VHS 的 format=None，不能用 H3 格式提前裁尾。仅未适配官方图使用 `prepare --pad-source` 与 `pre_padded_tail_trim` 加载已补齐的 G 帧，两条路径不混用。
3. Picture 1～4 对应实际连接的 ref_1～ref_4。优先按源画幅改绘可辨关键帧，转身、背面、换构图等需要时才补图。身份照不等于改绘帧，未制作不报已接入。pins 要么全空，要么每图一个，取转换、裁切后 24fps 本窗口的 0～N−1，不绑定补帧。未核实时留空并标待核；强制接缝未全绑不得报就绪。绑定不保证像素复现。
4. 音频只保留源轨或静音。没有独立 Audio 参考输入，不凭画面改动增配音效；用户要换声、换台词或配乐时说明需另行处理。

## 写词、复核与交付

按[字段及时间规则](references/rules.md)交一个完整六字段英文块：`subject_definitions` → `summary` → `retention_analysis` → `detailed_description` → `overall_soundscape` → `non_diegetic_music`。沿源片实际动作和切镜，不新增切点。逐项核查要求与事实在模型实际接收的句子、源帧、改绘图或 pins 中是否落地；不靠分析表、文件名或证据编号传达。按需补中文译稿。

- 文本校验：`python scripts/validate_prompt.py --prompt prompt.txt --request request.json`。无参数文件时省略 --request，只检查文本；另复核真实切点、身份、动作与保留边界。
- 文件交付时按[事实绑定与编译](references/model-input.md#事实必须落到生成正文)准备 analysis.json、sections.json、request.json，先核对[静音与强制接缝](references/delivery.md#静音与强制接缝)再调用 compile_delivery.py；只在实际模板连线核验后才交 api.json。按[素材与回复清单](references/delivery.md)列参数和直链。机械通过不是素材已备、语义准确或成片验收，未实际生成不得声称已完成编辑。
