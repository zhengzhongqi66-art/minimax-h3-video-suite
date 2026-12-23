# H3 技能组

四个技能在本仓库统一维护。保留同级目录结构，确保跨技能的相对链接可用。

| 技能入口 | 职责 |
| --- | --- |
| [minimax-h3-video-suite](minimax-h3-video-suite/SKILL.md) | 综合入口、任务分流、原创规划 |
| [h3-prompt-writing](h3-prompt-writing/SKILL.md) | 普通 H3 写词、配时、交付检查 |
| [minimax-h3-video-reverse](minimax-h3-video-reverse/SKILL.md) | 视频反推、内容拆分、动作迁移、成片纠偏 |
| [viggle-remake-prompt](viggle-remake-prompt/SKILL.md) | Viggle Remake 专用编辑和节点输入 |

综合入口下的 references/creative/ 存放创作方法；references/modules/ 和 references/live-concert.md 仅供追溯。

## 维护与回滚

以仓库为准修改。跨技能改动一起检查引用、运行相关测试，再用 git diff --cached 核对并一起提交。不要提交缓存、密钥和本地素材。

Git 提交不会自动更新 Codex。需要部署时，先比对并备份 ~/.codex/skills/ 下对应的技能目录，再按同名目录同步确认过的版本，不要覆盖其他技能或复制仓库根目录。

用 git revert <提交号> 撤销已提交的改动。已部署的版本需要另行恢复。
