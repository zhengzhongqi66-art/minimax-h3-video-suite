# 安装与维护

**入口排查**：能找到综合入口却不能调用写词或反推时，先检查四个目录是否同级，以及每个目录下是否能直接看到 `SKILL.md`。

[返回项目首页](../README.md) · [更新记录](../CHANGELOG.md)

## 安装目录

下载并解压[正式版](https://github.com/zhengzhongqi66-art/minimax-h3-video-suite/archive/refs/tags/V1.0.1.zip)。复制四个完整目录，包括各自的 references、agents 和已有的 scripts 等子目录。四个技能通过相对路径互相引用，请保留原名和同级结构。

```text
~/.codex/skills/
├── minimax-h3-video-suite/
│   └── SKILL.md
├── h3-prompt-writing/
│   └── SKILL.md
├── minimax-h3-video-reverse/
│   └── SKILL.md
└── viggle-remake-prompt/
    └── SKILL.md
```

上图只展示入口。Windows 默认目录为 `%USERPROFILE%\.codex\skills`。如已自定义 Codex 主目录，请使用其下的 `skills` 目录。

## 验证安装

新开会话，输入 `$minimax-h3-video-suite`，尝试[首页的咖啡短片示例](../README.md#快速开始)。如果入口不可用，先检查是否把 ZIP 解压后的外层文件夹也复制了进去。如果能调用入口却找不到写词规则，请确认另外三个目录与它同级。

文字创作可直接试用。反推视频需要当前环境能读取相应素材；只提供文字转写时，无法据此核实镜头、动作和声音落点。

## 更新与回滚

- **复制安装**：先将四个原目录备份到技能目录之外，再换入同一版本的四个目录。回滚时整组恢复，避免新旧规则混用。
- **链接安装**：若使用 Windows 目录联接（Junction）或符号链接，直接更新链接指向的仓库。未提交改动和分支切换也会影响下次读取。不要用解压覆盖的方式更新链接目录。
- **恢复独立安装**：先保存仓库改动，核对每个链接的类型与目标，仅移除链接本身，不递归删除目标内容。再将备份的四个原目录放回技能目录。

## 维护约定

四个技能共用根目录的 [VERSION](../VERSION)。修改时检查跨目录引用及相关示例，提交前核对 `git diff --cached`。不要提交本地素材、密钥或缓存。正式版使用带注释的 Git 标签，历史标签保持不变。

综合入口的 [creative](../minimax-h3-video-suite/references/creative/index.md) 是创作方法索引。其 references/modules/ 和 references/live-concert.md 仅供追溯。反推模块自带的上游教程记录了早期用法，本套件以四个 SKILL.md 的当前规则为准。
