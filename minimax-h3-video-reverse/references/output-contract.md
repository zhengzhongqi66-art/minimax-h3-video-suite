# 反推补充交付

普通工坊稿以[写词核心](../../h3-prompt-writing/SKILL.md)为准，源证据按[反推交接](h3-adapter.md)整理。只在请求的范围补充下列内容。

## 状态说明

需要状态说明时放在复制块外。下例只适用于待确认的叙事任务，明确动作迁移不进入此等待状态：

```yaml
analysis_status: PARTIAL
scope: visual
audio_status: unavailable
timestamp_precision_s: 0.1
intent: faithful
interaction_status: WAITING_FOR_CONFIRMATION
notes: 视觉范围已核对；声音内容未核实。N/A 不代表原片静音。
```

上述只是格式示例，不得直接沿用为当前任务事实。若 `audio_status: unavailable` 而源音轨存在并打算沿用，在状态说明中另写 `audio_delivery: original_track_handoff`；`N/A` 不是音轨交接。能力不足时返回：

```yaml
analysis_status: BLOCKED
missing_capability: 无法读取完整视频及其时间线
required_input_or_capability: 可访问的完整视频与视频理解能力
```

## 按需补充

- 明确要首尾帧、逐镜动态描述时才附加。静态图稿独立写所选瞬间的媒介、观察方向、可见表面、构图、姿态、比例、光色和必要文字，不提前给后续结果。正面可见的开口不能当作全局属性，隐藏面需要相应证据。
- 动态稿从该姿态开始，写保持项、真实动作与运镜、环境变化及可见截止；稳定身份不锁死材料展开、形变与遮露。切后按新状态建立，不补虚构复位。图稿不等于已生成的参考图，不改变工坊片段数。
- 只改受影响的段落。用户要求压缩、改成一镜到底或重排时，标明原始事件、保留范围和目标变化；核对各段累计偏差与尾部覆盖，不擅自变速或丢弃片尾。叙事确认的复用见[确认边界](narrative-confirmation.md)。
- 明确要文件再交到用户指定目录或项目下新的 `outputs/h3-reverse/<run>/`。记录必要的素材版本、理解与改编范围，不公开私人记录，不写进已安装技能。

## 可选机器契约

仅用户明确要兼容 v2 机器契约时才用 `examples/evidence-contract.input.json` 的 v2 事实结构，另按 [确认协议](narrative-confirmation.md) 建立真实任务的 narrative_review，再按 [证据契约](evidence-contract.md) 编译和复核。若选择最终装配原声，可选填 `audio_handoff: {"method": "postproduction_copy"}`，同时把 `scripts/probe_video.py` 返回的 `audio_track_present`、`audio_stream_index`、`video_start_s`、`audio_start_s`、`audio_duration_s` 记入 `source`；编译器给 T2VA/I2V 各自生成连续映射与音频相对画面起点的偏移，严格本地校验核对真实流索引。这条路线只声明音轨交接，不声称口型已同步；Ref2VA 六段格式仍按平台能力单独交接。

教学输入没有用户确认，只能编译为兼容草稿；不能复制它绕过新任务确认。首帧与 Motion、H3 三字段都来自同一组事实；直接改派生文案会被拒绝。每条交付路线必须独立覆盖源时间线，分段首帧必须符合切分点当前状态。用户素材路径、截图与证据账本留在私有运行目录。

仅兼容的三字段稿可独立校验，六字段不得使用此命令：`python3 scripts/validate_prompt.py PROMPT.txt --mode I2VA --duration 4 --source-shot-count 1 --audio-omitted`。`--source-shot-count` 是该 Job 覆盖的真实源镜数，来自人工观察，脚本不识别切镜；I2VA/FL2VA 多源镜会被拒绝。只有用户已明确授权改连续运动且改编已记录，才可声明 `--continuous-adaptation`，该开关不是授权证据。脚本只读文件、复用已有三字段与单镜门槛；不判断素材、平台上限或视觉语义。

`examples/contract.json` 是 v1 兼容格式草稿；不能声明生成就绪。v2 中 `generation_ready` 会要求当前叙事确认或明确豁免、有效媒体/语义复核、已核实平台时长和本地素材哈希通过，但仍不代表模型已运行或输出已通过相似度检查。教学例的资源未附带，该值必须为 false。
