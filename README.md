# H3 技能组

当前版本：**[V1.0.0](VERSION) 正式版**（四个技能统一版本）。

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

本机 ~/.codex/skills/ 下的四个同名目录通过 Windows 目录联接（Junction）指向 D:\H3技能组 下的对应目录。保存后两边读取同一份文件，无需同步。未提交的修改和切换分支也会影响下次读取。已加载的会话如仍沿用旧内容，请新开会话。联接不随 Git 克隆迁移。

用 git revert <提交号> 撤销已提交的内容修改。若要恢复独立安装，先保存当前修改，核对每个联接的类型和目标，仅移除联接本身（不要递归删除内容），再从 ~/.codex/skill-backups/ 对应备份中将四个原目录移回 ~/.codex/skills/。
