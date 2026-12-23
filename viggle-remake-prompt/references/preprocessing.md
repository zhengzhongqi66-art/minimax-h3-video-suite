# 24fps预处理、向上取合法帧数与连续分段

模型内部要求24fps、frames=17n+5且90～345。真实内容长度和内部生成长度分开：对每个1～345帧窗口N，G=max(90,5+17×ceil((N-5)/17))。只复制最后真实帧补到G，生成后保留前N帧；不减速、不循环、不删除网格余数。

## 单段长度与两条输入路径

例：1→90、60→90、90→90、100→107、201/202→209、264→277、300→311、344→345、345→345。最终输出始终为左侧真实N帧。

默认原生工作流路径：prepare输出包含全部N帧真实内容的source.mp4，嵌入该段原声；frame_adapter=native_tail_pad_trim_v1，source.frames=N。VHS_LoadVideoFFmpeg支持把本地MP4/WebM/MKV/GIF拖到节点内上传，force_rate=24、format=None、frame_load_cap=0、start_time=0，vae/meta_batch留空。format=H3会自行裁掉余数，不能用于这条路径。GetImageSize.batch_size读取N，Math Expression计算G，ImageFromBatch(-1,1)抽尾帧、RepeatImageBatch复制max(1,G-N)次、ImageBatch追加、ImageFromBatch(0,G)精确送入官方RemakeConditioning。解码后ImageFromBatch(0,N)，Trim Audio Duration(0,N/24)，最后24fps合成保存。多复制的一帧仅解决RepeatImageBatch最小值1，由取前G帧去除。N>345应停止并先分段，不能把N静默截到345。

未适配官方图路径：prepare --pad-source直接把末帧物化补到G，原声尾部只补静音，frame_adapter=pre_padded_tail_trim，source.frames=G。官方图生成G帧后仍须另行裁到N；可用assemble完成。已物化补尾文件不要拖入按输入帧数自动恢复长度的原生工作流，否则G会被误认为真实N。

## 执行顺序与切点取证

```text
python scripts/preprocess_video.py scan original.mp4 --output task-new
python scripts/preprocess_video.py prepare task-new --cuts task-new/cut_decisions.json
# 只有使用未适配官方图时，改为 prepare ... --pad-source
```

scan生成24fps归零副本normalized_24fps.mp4、scan.json、候选切点前后五帧、cut_review.html及决策示例。重采样不改变播放速度；奇数尺寸最多边缘补1像素。H.264 CRF16转码不是像素逐位无损。内部48kHz PCM原声按源片首个实际PTS对齐；交付MP4内嵌AAC，不要求单独加载WAV。

实际查看候选邻帧，排除闪光、快速运动假切并检查漏检。cut_decisions.json的normalized_sha256取scan.json；confirmed_cut_frames填写已视觉确认的新镜头首帧零基索引：

```json
{"normalized_sha256":"从scan.json读取的哈希","confirmed_cut_frames":[]}
```

没有切点决策时按连续镜头规划，不能宣称真实硬切已核实。抽帧与候选分数不是视觉复核。

## 长于345帧的分段

各窗口真实内容覆盖[0,total_frames)，相邻无重叠、无缺口；sum(valid_frames)=total_frames，discarded_tail_frames=0。每段真实N≤345，单独向上补齐至G≤345；内部填充永远不计入覆盖区间。

剩余长度>345时，先为后续留至少90帧；允许范围内优先选本段起点后至少90帧的最靠后已确认硬切，否则在latest=min(start+345,total-90)处分开。真实切点不必落在17n+5网格，因为合法网格由临时补尾解决。最终窗口保留全部剩余内容；全片不足90帧也可单独补到90生成。这是确定性方案，不保证全局最优分段。

例：600帧且已确认硬切300→真实300+300，内部生成311+311，各输出300帧；363帧无硬切→真实273+90，生成277+90，最终保留363帧。346帧不会生成345+1，默认分256+90以避免极短尾段。

preprocess.json记录各段start_frame、end_frame_exclusive、valid_frames=N、render_frames=G、padding_frames=G-N、loaded_source_frames、frame_adapter、source_time_range_s和internal_hard_cuts。默认source.mp4的实际输入长度N；--pad-source实际长度G。素材哈希不匹配需重做scan，不能沿用旧帧号。

## 连续镜头接缝参考

forced_continuous边界提取前段最后真实帧prev_last_source.png与后段首帧next_first_source.png，记录reference_plan.json。两帧相邻且姿态可不同，必须分别改绘为同身份/衣物的prev_last_target.png与next_first_target.png；原始截图不是成品目标图。

前段尾pin=valid_frames-1，后段首pin=0。例如273+90：前图全局272/本地272，后图全局273/本地0；不能把生成长度277的末帧276当作真实接缝。后段不能复制前段尾图代替自己的首帧。缺图标pending_repaint，不编译为投产就绪。每段1～4图；有强制接缝的段按[接缝清单](delivery.md#静音与强制接缝)全绑，无强制接缝才可全不绑。

## 提示词与编译交接

每段正文从真实窗口起点零时刻描述，所有动作、切镜、时码和pins以真实内容N为界；不能把补尾写成原片事件。模型仍生成G帧，输出裁掉末尾G-N帧。正文保留完整真实尾部动作。

```json
{"fps":24,"frames":209,"render_frames":209,"valid_frames":202,"padding_frames":7,"trim_rendered_to_first_frames":202,"frame_adapter":"native_tail_pad_trim_v1","source":{"file":"source.mp4","fps":24,"frames":202}}
```

以上只是帧数元数据示例；request还需mode、references、audio等字段。原生路径必须使用经过校验的适配图；编译器验证补尾、自动frames和输出裁剪连接，保留frames的动态链接。物化路径改frame_adapter为pre_padded_tail_trim、source.frames为209，输出裁剪不可省略。对账字段不是官方RemakeConditioning的新输入。必要接缝图须真实连接且target_status=ready。

## 合并与验收

```text
python scripts/preprocess_video.py assemble task-new --renders render-001.mp4 render-002.mp4 --output assembled.mp4
```

接受每段已裁为N帧的适配图输出，或未裁的G帧官方图输出；其他长度报错。先各取前N帧再拼接，有主轨时自动铺一次并裁到total_frames/24秒。最终FFprobe帧数必须等于规范化源片总数，且24fps、H.264/yuv420p；保留原声时嵌入AAC，静音时按[交付规则](delivery.md#静音与强制接缝)另存去轨并复核。视觉核查接缝、动作、身份与音画同步；未实际生成不宣称模型效果通过。
