# H3 技能组

本仓库维护 [MiniMax H3 视频工坊综合入口](minimax-h3-video-suite/SKILL.md)。日常修改以仓库为准，先检查 git diff，再提交。提交不会自动更新 Codex 安装。

- agents/openai.yaml：技能展示信息。
- references/creative/：创作方法及索引。
- references/modules/ 和 references/live-concert.md：来源存档，不作为当前运行规则。

以上路径均相对于 minimax-h3-video-suite/。三个同级依赖 h3-prompt-writing、minimax-h3-video-reverse、viggle-remake-prompt 由外部维护，跨技能链接在完整安装目录下解析。

需要更新本机时，先比对并备份 ~/.codex/skills/minimax-h3-video-suite，再将确认过的技能目录同步到该位置。不要将整个仓库复制到技能目录。撤销已提交的修改可用 git revert <提交号>；已部署的版本需另行恢复。
