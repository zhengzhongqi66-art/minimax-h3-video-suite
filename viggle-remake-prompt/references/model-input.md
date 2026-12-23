# 以真实模型入口交付信息

依据为官方ComfyUI节点的实际INPUT_TYPES与run实现，不凭旧H3流程推测。快照见node-contract.json，包含上游地址、源码SHA256、输入类型与范围；变化时先核对官方实现，再更新快照和适配代码。官方示例原文决定六段词的用法。此契约不把新增分析字段当模型接口。

| 信息 | 实际交给谁 | 格式／限制 |
| --- | --- | --- |
| 文字 | RemakeConditioning.prompt | 一个STRING，顺序固定的六段英文；节点原样使用 |
| 源视频 | LoadVideo→GetVideoComponents→source；或VHS→原生补尾→source | IMAGE帧序列，预先转换为24fps；不是把视频路径写进prompt |
| 目标视觉 | LoadImage→ref_1…ref_4 | IMAGE；按实际连接顺序对应Picture 1～4；节点编码成参考latents |
| 精确帧绑定 | pins | 逗号或空格分隔的窗口内整数索引STRING；全绑定或全不绑定 |
| 输出时长／尺寸 | frames、short_edge | 实际INT输入；frames满足17n+5和节点范围 |
| 原声 | GetVideoComponents.audio或VHS_LoadVideoFFmpeg.audio→audio | AUDIO可选输入；不连接为静音；文字不能传递原波形 |
| 编码与解码 | clip、vae、audio_vae | 真正的CLIP/VAE连接；不能由文件名文字替代 |

source和目标图经过VAE形成minimax_refs，绑定图另形成minimax_keyframes；文本侧用Video/Picture标签与prompt构造条件。不要宣称普通文件路径、分析表、JSON附件或代码块外注释会自动被模型读取。desired_action等自造字段不能直接送入节点。

## 事实必须落到生成正文

analysis.json保存需求与证据，不直接喂给模型。sections.json保存最终六段与可追溯句子：

```json
{
  "sections": {
    "subject_definitions": "完整英文正文",
    "summary": "完整英文正文",
    "retention_analysis": "完整英文正文",
    "detailed_description": "完整英文正文",
    "overall_soundscape": "完整英文正文",
    "non_diegetic_music": "完整英文正文"
  },
  "bindings": [{"fact_id": "F1", "section": "detailed_description", "quote": "该字段中实际存在的一段英文句子"}]
}
```

占位内容只是结构说明，不能直接编译当成投产稿。bindings由写作者在核对语义后填写；quote必须逐字存在，不能把证据ID留在正文代替自然语言描述。所有required=true的重要事实和编辑引用事实都必须有落点；“fully_preserved everything”不能语义替代具体关键信息。编译器能查引用与文本落点，不能判定句子是否忠实，需再人工逐项反查。

analysis.json的最小交接结构：

```json
{
  "source": {"visual_status": "reviewed", "audio_status": "unavailable"},
  "requirements": {"changes": "用户明确的改动", "preserve": "用户明确的保留项", "open_questions": []},
  "facts": [{"id": "F1", "origin": "observed", "detail": "源事实", "evidence": ["已实际查看的帧或片段及源时间"], "required": true}],
  "edits": [{"source_identifier": "可区分的源对象或新增区域", "operation": "replace", "target": "用户指定目标", "fact_ids": ["F1"]}],
  "anchors": [{"picture": 1, "status": "ready", "target_file": "ref1.png"}]
}
```

observed必须有实际查看来源；用户要求用user_provided并记录要求来源。未知推断不能改成observed。只有partial时仍可分析，但编译就绪成稿应先补关键取证；无声目标不要求听音，保留源轨但未核听不妨碍传递原轨，只能不描述未听到的具体内容。

request.json沿用rules.md的真实参数结构。编译：

```text
python scripts/compile_delivery.py --analysis analysis.json --sections sections.json --request request.json --output delivery-new
```

输出prompt.txt（唯一生成正文）、conditioning_inputs.json（字面节点输入，不是独立可执行图）、request.json（素材与生成/真实长度）、delivery_report.json（事实落点与检查）。给--api-template时支持两种已核验入口：LoadVideo→GetVideoComponents官方图，以及VHS_LoadVideoFFmpeg→原生补尾/裁剪适配图。原生图必须保留自动frames链接并验证完整补尾、输出N帧裁剪与音频裁剪连接；编译器不能只改视频路径后覆盖G为固定数。其他未知类/多条件图仍明确报错，不猜接口。输出api.json不自动入队。

编译后状态为格式／连接声明通过；不是视频像素、语义、音画效果通过。投产前仍需核对本地素材上传／路径存在、目标图已改绘、实际模型和运行入口。未知模板接口需先读取真实schema；不能写一个看起来像API的JSON宣称已能运行。

长片先执行[预处理](preprocessing.md)，各段真实区间连续、无丢帧。frames=render_frames=向上对齐的G，valid_frames=N，padding_frames=G-N，trim_rendered_to_first_frames=N。默认frame_adapter=native_tail_pad_trim_v1，实际加载未补尾source.frames=N，官方source端由工作流补至G；若frame_adapter=pre_padded_tail_trim则source.frames=G，文件已含临时尾帧且输出仍需裁回N。官方节点源码与schema保持不变。所有pins/真实事件时码止于N范围，不能绑定补帧。合并各前N帧，原声一次合入，最终长度等于规范化全片长度。