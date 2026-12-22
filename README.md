# 短故事导演台 · StoryDirector

一款基于 **PyQt5** 打造的桌面可视化短故事创作工具，面向 **知乎盐选 / 番茄短故事（10,000–15,000 字）**。

你的工作只负责当 **导演拍板** —— 每一步程序都会端出 3～4 套差异化剧情选项（支持「换一批选项」和输入导演指令），确认框架后按 **9 场施工表逐场流式生成完整万字短故事**。

核心方法论整理自《老白故事课 25 节实战学习笔记》：
> 先让读者在乎，再把局面往下摁、往上拔；结构只是脚手架，最后要用人物在压力下的选择、一个动作和一句人话把它拍出来。

---

## 核心特性

- **7 步交互式导演工作流**
  1. **灵感抓核**：选平台（知乎盐选 / 番茄短故事）、目标字数（1 万 / 1.2 万 / 1.5 万字）、人称视角，按灵感五来源 + 三原型（钓鱼/对弈/困境）生成 4 个故事核。
  2. **立项五问**：3 套完整「立项五问 + 规定情境 + 讨喜三招 + 中心问题三层」方案。
  3. **五拍四句**：3 种走势（稳健反杀 / 高能双反转 / 代价催泪），标出两次「成功转折」与约 40% 付费卡点，内置 **原生 `+/-` 情绪曲线绘图**。
  4. **人物弧光**：两记核心转折、价值观行动对照表、对手镜面与有主体性的 B 故事线。
  5. **高潮倒推**：宣泄式 / 含蓄式 / 代价式高潮，三层同爆 + 伏笔道具埋收清单 + 似而不同终场镜像。
  6. **九场施工表**：每场起点价值 ≠ 终点价值，带「起/承/转/收」动作—反应节拍；任意一场支持 **「换 3 种走法」** 或直接 **「微调」**。
  7. **万字成稿与体检**：多线程非阻塞 SSE **逐场流式生成**（带前情场记摘要防跑偏）、支持随时停止与单场重写、内置 **6 项老白改稿快捷精修**、**16 问成稿体检报告**（0–2 分制）、一键复制与导出 `TXT` / `Markdown`。
- **原生支持 Google Gemini & 主流 OpenAI 兼容接口**
  - 一键预设：**Google Gemini**（`gemini-2.5-flash` / `gemini-2.5-pro`）、DeepSeek、Kimi (Moonshot)、通义千问、智谱 GLM、OpenAI、任意自定义兼容接口。
  - 密钥仅保存在本地 `data/config.json`（已被 `.gitignore` 忽略，绝不上传 GitHub）。
- **开箱即用演示模式**：不填 API Key 也能完整体验全部 7 步拍板流程、情绪曲线、九场替换、流式演示与 16 问体检。

---

## 两种使用方式（任选其一）

### 方式一：可移植 Antigravity 插件 / 通用 Skill（零 API Key，强烈推荐）

仓库内 `antigravity-plugin/story-director/` 是一个**开箱即用、可移动、可分享**的插件包（纯 JSON + Markdown），直接用 Antigravity（或其他支持 `SKILL.md` 的 Agent）自带的思考能力陪你一步步拍板、写完 10,000–15,000 字小说：

```bash
# Windows 安装到全局插件目录
Copy-Item -Recurse "antigravity-plugin\story-director" "$env:USERPROFILE\.gemini\config\plugins\story-director"

# macOS / Linux 安装到全局插件目录
cp -r antigravity-plugin/story-director ~/.gemini/config/plugins/story-director
```

安装后在任意对话中直接说：
> “启动短故事导演台，带我写一篇 1.2 万字的知乎盐选短故事”

### 方式二：PyQt5 桌面可视化程序（支持接入 Gemini / DeepSeek 等 API）

```bash
# 1. 克隆仓库
git clone https://github.com/chenlaowang/story-director.git
cd story-director

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动桌面应用
python main.py
```

---

## 接入 Google Gemini API

1. 前往 [Google AI Studio](https://aistudio.google.com/) 申请 API Key（`AIza...`）。
2. 启动程序后，点击左侧 **「○ 演示模式 · 点击配置 Key」**。
3. 点击 **Google Gemini** 预设按钮，会自动填入：
   - Base URL：`https://generativelanguage.googleapis.com/v1beta/openai`
   - Model：`gemini-2.5-flash`（追求更强文笔可改为 `gemini-2.5-pro`）
4. 填入你的 API Key → 点击 **「测试连接」** → **「保存配置」**。

---

## 项目结构

```text
├── main.py              # 启动入口（高分屏适配）
├── app_window.py        # PyQt5 主窗口与 7 步导演工作流
├── widgets.py           # 情绪曲线 QPainter 组件、配置/微调/备选/体检弹窗
├── director_engine.py   # 故事原则 Prompt 编排、流式生成、场记摘要与 16 问诊断
├── demo_engine.py       # 演示模式兜底引擎
├── llm_client.py        # OpenAI 兼容 HTTP + SSE 流式客户端
├── principles.py        # 《老白故事课》原则、16 问、20 技与平台预设
├── storage.py           # 本地 JSON 持久化
└── requirements.txt     # 依赖清单
```

## License

MIT
