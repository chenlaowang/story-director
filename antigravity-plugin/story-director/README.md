# 短故事导演台（StoryDirector · 可移植插件）

零 API Key、直接用 **Antigravity 自身思考能力** 驱动的 7 步互动短故事写作插件。面向 **知乎盐选 / 番茄短故事（10,000–15,000 字）**，完整内置《老白故事课 25 节实战学习笔记》。

## 如何安装 / 移动 / 分享给朋友

### 方式 1：作为 Antigravity 全局插件（推荐）
把本目录整个 `story-director/` 复制到目标电脑的全局插件目录：
- **Windows**：`%USERPROFILE%\.gemini\config\plugins\story-director\`
- **macOS / Linux**：`~/.gemini/config/plugins/story-director/`

重启或下一轮对话自动生效，之后随时在**任何工作区**对 Antigravity 说：
> “启动短故事导演台，带我写一篇 1.2 万字的知乎/番茄短故事”

### 方式 2：作为团队 / 项目级插件
把 `skills/story-director/` 复制到任意项目的 `.agents/skills/story-director/` 目录下，提交进 Git，团队成员打开仓库即可共用。

### 方式 3：分享给其他 Agent（Claude Code / Codex / Cursor 等）
`skills/story-director/SKILL.md` 采用标准纯 Markdown 技能格式，同样可以直接拷贝到其他 Agent 的技能目录或作为系统提示词使用（若无 `ask_question` 弹窗工具，会自动降级为编号选项文本互动）。
