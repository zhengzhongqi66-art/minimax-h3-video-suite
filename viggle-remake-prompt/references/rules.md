# 官方规则与 Remake 适配

依据：[Viggle PROMPTING.md](https://huggingface.co/Viggle/Viggle-Remake/blob/main/PROMPTING.md)、[MiniMax全参考规范](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md)、[十例](examples.md)。固定提交与校验值见sources.json；保留十例原文，长手册只提炼相关规则。

## 两套资料的差异

| 内容 | H3通用指南 | Remake专项用法 |
| --- | --- | --- |
| 正文 | 六段固定顺序，英文 | 沿用；台词、歌词、画面文字保留原语言 |
| 任务词 | video editing、audio reuse等 | swap原例还用character replacement；可沿用，保留音轨时可补audio reuse |
| 可见关系词 | fully_preserved、partially_preserved、attribute_transfer、weak_reference | 原例还实际用removed、replaced、new、changed；swap的Picture用reference；不能当作格式错误删掉 |
| 首镜 | Shot 1标开场，后镜用At时码 | Remake原例在首镜内部也写起点与动作时间；动作节点不是切镜 |
| 字数 | 普通生成描述常350～500英文词 | 指南明确编辑任务按复杂度变化，不为凑字数增造内容 |
| 音频 | 通用模式能引用音色或生成声音 | 当前Remake保持源音轨条件，经VAE编解码，不能生成新台词或承诺逐位保真 |

专项资料确定编辑语义与素材职责，通用规范补充标签、镜头和声音表达。不要把通用关系词当作涵盖专项示例的封闭枚举。十例都是单连续镜头；多镜头时码必须来自实际源片，不能从示例推断切点。

## 字段落地

`subject_definitions`：Video代表整体源素材和时间结构，Subject代表可追踪可见内容，Picture代表目标帧或视觉来源。一个Subject可由多图定义，一图可提供多人。替换人物要写原演员的辨识信息和目标身份。待删除物体也可单独定义Subject。

`summary`：以任务类型前缀开头，表明目标为Video 1的编辑版，再写具体变化与保留范围。不能写“所有内容完全不变”来笼统概括。

`retention_analysis`：给每个需追踪标签写关系和范围。移除物体时根据素材覆盖底座、影子、反射及遮挡后的填补；新增时给尺度参照、画面区域和出现时刻；换背景时分清人物保留与环境替换。fully_preserved描述该标签已定义的职责，不代表整张源图禁止编辑。

`detailed_description`：一两句视觉设定后进入Shot。保留源片真实切镜、运动方向、接触点与顺序，把关键状态写到对应时刻。首次出现重要Subject时写外观、位置和动作；之后保持同一编号。双人要明确体型、头部、服饰归属。只有源片确有镜面时才写反射；flamingos原例概述“反射不变”与正文“反射也换角色”存在表述歧义，新词应明确镜面环境保留、目标角色倒影同步改变。

`overall_soundscape`：源音轨沿用，已知时描述原环境声和说话；不新增鲸鸣、火山或雷声。audio插口未接时为静音。用户要求变声、新台词或新配乐时，说明需要额外声音步骤，不伪装成当前Remake接口支持。

`non_diegetic_music`：按实际沿用源音乐，确认没有则N/A。十例的N/A是其打包习惯，部分例子的音乐已在overall_soundscape描述；不能将N/A解释成静音。

## 标签、对白与文字

- 此适配器只有一个源视频，使用Video 1；Picture按连接顺序编号。Subject跨字段与镜头保持身份，交叉或遮挡后不重新认领。
- Audio不因视频带声音自动出现。此入口没有独立音频参考端口；其他入口的声音引用能力不能直接移植。
- 用户要求把已提供的精确对白写入时，使用原语言的 `<d>[Chinese] ...</d>` 或相应语言写法；实际发声主体使用稳定的(S1)等编号。源音轨沿用任务不强制转录所有台词。听不清写unclear，不编造；不能将源轨沿用改成新配音任务。
- 不自动翻译台词、修改事实数字或删除源标识／字幕／印刷。只按用户改动范围处理。
- 不添加制作报幕；不虚构当前入口不存在的negative_prompt、cfg等提示词字段。

## 参考帧、帧数与声音边界

推荐在需要独立视觉锚点的镜头准备改绘帧；转身、新人物或构图变化时补图。一次1～4张，更多图可规划分窗；未接入图片不能说模型已收到。

pins要么全部空，要么每图一个。使用24fps窗口内从0起算的索引，不是原视频全局帧号。第p帧在p/24秒；先核对真正抽帧，不能仅凭四舍五入就声称图片精确匹配。

绑定图也持续作为普通参考。keyframe_until=0.9是采样sigma阈值，不是“视频前90%时间绑定”。无pins时仅引导视觉，不保证落在某时刻。

当前适配器fps=24，frames=17n+5且90≤frames≤345。内部生成时长frames/24；真实内容/最终交付时长valid_frames/24，最后真实帧时刻(valid_frames-1)/24。动作和Picture锚点以真实内容为界，pin不能指向临时补帧。近似示例时间不能覆盖真实抽帧记录。常用约12秒不等于294帧硬上限。

先按[预处理规则](preprocessing.md)规范为24fps并复核硬切。每段真实N∈[1,345]，frames=G=max(90,5+17×ceil((N-5)/17))；只在尾部临时复制末帧，生成后裁回N，原声裁到N/24秒。默认不丢原片尾帧、不循环、不变速。长片先按真实内容分段，各段单独补齐和去补尾。默认短边480，736更耗资源。画幅不同的绑定图会被缩放/裁切，优先按源窗口画幅改绘。未知帧数/fps明确未核对。

## 时间是切点、动作还是画内文字

- 只在 `detailed_description` 把实际换镜另起一行，依次写 `[Shot 1]`、`[Shot 2] At 00:02.000, ...`。首镜可沿用原例的 From / At 动作起点；第二镜起，段首切点用本窗口核实值，须大于零、严格递增且早于 N/24。不要用镜中动作、其他字段的镜号引用冒充切点。
- 时间范围可写 `From 00:00.000 to 00:03.750`，终点可等于真实内容结束；多个动作或图片可共享同一时刻。镜内事件和参考帧另按实际时序复核；文字校验不反推真实切镜或帧位。
- 画内钟表、字幕等字面量用引号标明，例如 `The clock reads "12:30".`。校验时不把引号内文字或 `<d>…</d>` 当作时码。正文中用带小数的时码或清楚的英文时间引导词，避免孤立的时分数字。

## 机械检查的输入

仅给 --prompt 可检查结构和切点次序；配 --request 再按真实内容检查时间上界、pins 和平台参数：

```json
{
  "mode": "edit",
  "fps": 24,
  "frames": 226,
  "short_edge": 480,
  "source": {"file": "source_24fps.mp4", "fps": 24, "frames": 226},
  "references": [
    {"picture": 1, "file": "ref1.png", "pin": 12, "kind": "painted_frame"},
    {"picture": 2, "file": "ref2.png", "pin": 190, "kind": "painted_frame"}
  ],
  "audio": "preserve_source"
}
```

这里数字仅示范结构，必须换成实际参数。所有pin缺省或null表示不绑定；部分绑定是错误。source.fps和source.frames未知可省略，报告会提示未核对。audio允许preserve_source或silent；其他目标需要额外声音流程。校验器不联网、不读大视频或权重、不生成视频，也不证明文件存在或语义正确。

使用适配工作流时声明frame_adapter=native_tail_pad_trim_v1，frames=render_frames=G，valid_frames=N，padding_frames=G-N，trim_rendered_to_first_frames=N，source.frames=N（未物化补尾）。未适配官方图需--pad-source，frame_adapter=pre_padded_tail_trim、source.frames=G，并保证生成后裁到N。没有适配声明的旧官方图仍要求source.frames≥frames且valid_frames=frames。不得把元数据声明当作实际补尾或裁剪连接。required_boundary_references仍必须为已改绘、已连接的真实帧，pin<N；这些字段不传入官方模型接口。
