# 中文台词的方言与口音

仅用于**新生成中文对白**，包括实际连接音色参考的情况。锁定原音不重配、不写台词或标签；静音不生成声音。要求“锁住同一原声又改口音”时说明冲突，只确认是保留录音还是另配。单纯移除音频参考不改变已定发音目标。

## 先定说什么，再定怎么读

1. 只想听某种发音：保留用户中文原词，数字按中文实际读法处理。改成当地口语、翻译成另一语言属于改词任务，只有明确要求才做。不要用错字、谐音、拼音、故意口吃、额外语气词或喊叫制造口音。
2. 为每个说话人确定原文、目标发音、语言标签、身份与声线、是否在画内、实际音频参考职责。声音说明写在角色句/发声动作/声音字段中，不塞进台词。一个 `<d>` 内只放一个标签和原话；纯自然语言交付不硬塞标签。多段及双语版沿用同一人的设定与逐句原话；指定切换语言时仅在该处切换。
3. 依据目标选择下列一条。未指定地域或外国口音，普通话用 `[Chinese]`，不要因外貌、国籍、场景或示例自动改腔。已指定的具体标签优先；效果存疑时在复制块外说明。

## 选路与角色句

- **说当地话**和**带地方口音说普通话**不同。粤语用 `[Cantonese]`，不把它拿来实现广普；成都四川话用 `[Sichuanese]`。角色句示例：`S1 is a native speaker of the Chengdu variety of Sichuanese. She reads the supplied Chinese lines with local pronunciation, tone patterns and everyday speech rhythm throughout.` 例如 `<d>[Sichuanese] 开了么？</d>`。换角色时按项目改人称和地域。
- **地域普通话**：台湾华语用 `[Taiwanese Mandarin]` 配自然台湾华语日常语调，不是台湾闽南语。东北强口音沿用下方沈阳背景与当地语流的组合，而非单加标签。没有相符成功记录时，先保留真实语言与目标描述，若给实验标签，明确写明待验证；不悄悄换成另一地区。
- **外国口音说中文**：明确母语、中文水平、目标强度和可听特征，不从国籍推断。用户要已试过的外国腔效果时，可用对应外语标签包中文原文，参考[效果边界](accent-test-results.md)。不是翻译。只接受常规中文标签时用 `[Chinese]` 配角色描述，说明此前可能仍像标准普通话。俄语效果不稳定，不能擅换德语。普通外语原文则按其实际语言，不套中文实验。

### 粤语和台湾华语（原手测角色句的可复用部分）

以下片段与后面的东北、德语示例都只展示发音写法，不是完整复制块。替换示例人物、称谓和台词，别把测试中的人数、性别、年龄、商品或地点当默认值。

广州粤语角色示例（D01 句式；用户确认的是粤语路线，并未指定具体版次）：

```text
S1 is a native speaker of Guangzhou Cantonese. She reads the supplied written Chinese using the pronunciation, tone patterns and speech rhythm of this local variety throughout.
<d>[Cantonese] 开了么？</d>
```

台湾华语角色示例：

```text
S1 speaks Mandarin Chinese with a distinct, natural Taiwanese accent in ordinary conversation. Her regional pronunciation and intonation are clearly audible throughout.
<d>[Taiwanese Mandarin] 开了么？</d>
```

### 东北加强版（按实际人物调整）

```text
S1 grew up in Shenyang and speaks Shenyang Dongbei Mandarin at home and with local customers. Keep a strong local accent across every line: regional syllable articulation, tone contours, sentence melody and connected speech at a comfortable conversational volume. Retain the same voice and the exact words throughout.
S1 asks:
<d>[Northeastern Mandarin] 开了么？</d>
```

### 主播与画外音（德语标签包中文的实验例）

```text
S1 is a native German speaker delivering a rehearsed Mandarin script. She reads the supplied Chinese script with audibly non-native pronunciation, retaining the same voice and pronunciation throughout. Preserve the supplied Chinese words exactly; do not translate them or add foreign-language words.
S1 looks into the lens and asks:
<d>[German] 开了么？</d>
S1 closes her mouth and listens. S2, the unseen camera operator, answers in his own native standard Mandarin from behind the camera:
<d>[Chinese] 开了！</d>
```

多轮对话在每次换人时标明谁接话、谁停口及声源位置；S1 后续每句保持所选标签，S2 独立，不写全局“所有人都有口音”。只有真实接入才分配 Audio 编号，说明绑定角色与特征；参考不相符要指出，不能承诺文字一定覆盖参考。明确不带参考就去掉引用，不继续索要。

## 多人串腔

- 先对齐每句的说话人、原词、口音和画内外位置。只修口音时，保持原词、语气词、重复和轮次不变；在台词外写交接、各自的发音和声线。不能靠换同义词、把短答拉长、删重复音或插入垫话换取“隔离”。发现标签或声源绑错才纠正对应项。
- 核听时先听完整交接，再比较同一人首次短答、后续长句和换回原说话人后的表现。分别判说话人归属、音色切换、口音是否独立、原词有无误读；画内口型另看画面。后一句正常不抵消前一句串腔；短句难辨就标存疑。指明哪一人、哪一句、哪个字，不把局部可疑说成全段失败或完全隔离。
- 对照只改一个因素。换词样本单列，不能算原句通过。更强的描述、更长的停顿、增加图片或提高采样设置都不是已证实的解决办法。需要本机先例时再查[听感记录](accent-test-results.md)。

## 交付复核

逐句核对中文原词和数字、标签、发声者、连续性、时长和口型；跨段引导不重念。回听目标地域、可懂度、漏字/翻译及后半段漂移。没听过不写实测。需验证时可先单人再加第二人；不自动生成、上传或改变锁音方案。
