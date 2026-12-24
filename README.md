<div align="center">

# MiniMax H3 Video Suite

**MiniMax H3 视频工坊 · 面向 Codex 的视频创作技能组**

[![Version](https://img.shields.io/badge/version-V1.0.1-00796B?style=flat-square)](https://github.com/zhengzhongqi66-art/minimax-h3-video-suite/tree/V1.0.1)
[![Codex Skills](https://img.shields.io/badge/Codex-4_skills-334155?style=flat-square)](#技能一览)

[快速开始](#快速开始) · [使用示例](#使用示例) · [技能一览](#技能一览) · [安装与维护](docs/setup.md) · [更新记录](CHANGELOG.md)

</div>

从一句创意、一段口播或一条参考视频出发，整理出可用于 H3 视频工坊的提示词、素材清单和分段计划。使用 Viggle Remake 编辑原片时，套件会改用专门的节点输入格式。

> **新用户从这里开始：** 安装全部四个技能，日常只需调用 `$minimax-h3-video-suite`。套件负责分析和编写生成输入，不包含视频模型，也不会自动上传素材或提交渲染。

## 快速开始

**1. 安装**　[下载 V1.0.1 正式版 ZIP](https://github.com/zhengzhongqi66-art/minimax-h3-video-suite/archive/refs/tags/V1.0.1.zip)，解压后将下表中的四个技能目录并排放入 `~/.codex/skills/`。不要多套一层仓库目录。已有同名技能时，先看[更新方法](docs/setup.md#更新与回滚)。

**2. 试用**　在 Codex 新会话中发送以下请求，无需参考视频：

```text
$minimax-h3-video-suite
做一条 12 秒、9:16 的手冲咖啡短片。固定机位，一镜到底。
从第一滴水落在咖啡粉上开始，最后停在杯口的热气上。
只要动作时间表和一条可复制的 H3 提示词，不加口播。
```

**3. 检查结果**　时间表应覆盖 12 秒，提示词应保持同一机位。可以继续说「最后两秒多留一点热气，前面注水加快」，直接修改这一版。

## 使用示例

### 同款食品带货 · 保留口播，去掉报价

附上原片和同款商品图，说明哪些话要留、哪些镜头要调整。

> 保留原片的试吃节奏和口播，不报具体价格，保留“一斤装”和链接引导。说到“有嚼劲”时拍清咬断后的断面，再留一口自然咀嚼。先给我分段计划。

[食品试吃镜头](minimax-h3-video-suite/references/creative/real-commerce.md#食品试吃) · [声音与口播](h3-prompt-writing/references/audio-modes.md)

### 参考片再创作 · 只借运镜

> 借参考片前 6 秒从俯拍降到平视的运镜，主体换成我上传的陶瓷杯。先列出每次角度变化能看到的杯身细节。原片只做分析，不用原声，也不沿用原商品卖点。

[视频观察方法](minimax-h3-video-reverse/references/video-observation.md) · [素材职责](h3-prompt-writing/references/reference-roles.md)

### Viggle Remake · 在原片上替换道具

> 用 Viggle Remake 把桌上的白杯换成蓝色搪瓷杯。保留手指遮挡、端杯轨迹和相机运动。先标明需要改绘的帧和固定点，再整理节点输入。

[编辑规则](viggle-remake-prompt/references/rules.md) · [交付格式](viggle-remake-prompt/references/delivery.md)

## 技能一览

按任务查看示例：[原创与分组](minimax-h3-video-suite/README.md) · [写词与配时](h3-prompt-writing/README.md) · [源片分析](minimax-h3-video-reverse/README.md) · [Viggle 编辑](viggle-remake-prompt/README.md)

| 技能 | 适合的任务 | 主要输出 |
| :--- | :--- | :--- |
| [minimax-h3-video-suite](minimax-h3-video-suite/SKILL.md) | 从创意开始，或不确定选哪条流程 | 创作方案、素材分工、任务分流 |
| [h3-prompt-writing](h3-prompt-writing/SKILL.md) | 写新稿、改对白、调整时长或续接 | H3 提示词、分段配时 |
| [minimax-h3-video-reverse](minimax-h3-video-reverse/SKILL.md) | 拆解参考视频、迁移动作、对照成片 | 镜头分析、动作映射、纠偏建议 |
| [viggle-remake-prompt](viggle-remake-prompt/SKILL.md) | 使用 RemakeConditioning 编辑原片 | 改绘帧、固定点、六字段提示词与节点输入 |

**换人时怎么选？** 想让目标图中的人物模仿参考视频的动作，走 [H3 动作迁移](minimax-h3-video-reverse/references/motion-transfer.md)。想在原视频里替换人物并保留摄影和时序，且使用 Viggle Remake 节点，走专用编辑流程。

## 来源与许可

本项目是独立整理的技能套件。创作方法参考 [MiniMax H3](https://github.com/MiniMax-AI/MiniMax-H3/tree/d21241f0a4b3acbb34c97dae47fa417b7065e438) 的部分技能。视频反推和 Remake 示例保留各自的来源记录与许可文件，使用相关内容时请分别查阅。

[反推模块来源](minimax-h3-video-reverse/references/provenance.md) · [反推模块许可](minimax-h3-video-reverse/LICENSE) · [Viggle 示例声明](viggle-remake-prompt/references/examples/NOTICE.txt) · [示例许可](viggle-remake-prompt/references/examples/LICENSE-CODE)
