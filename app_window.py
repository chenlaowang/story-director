"""主窗口：短故事导演台（PyQt5 可视化桌面应用）。"""

import os
from typing import Any, Dict, List, Optional

from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from director_engine import (
    diagnose_draft,
    generate_step_options,
    stream_generate_scene,
    stream_polish_scene,
    summarize_scene,
)
from llm_client import has_valid_api_key
from principles import DIRECTOR_STEPS, POLISH_TECHNIQUES
from storage import (
    create_session,
    delete_session,
    get_config,
    get_sessions,
    upsert_session,
)
from widgets import (
    APP_STYLESHEET,
    AsyncTaskThread,
    DiagnosisDialog,
    EmotionCurveWidget,
    SceneAlternativesDialog,
    SceneEditDialog,
    SettingsDialog,
    confirm_delete,
)

STEP_KEYS = {1: "seed", 2: "engine", 3: "spine", 4: "arc", 5: "climax", 6: "scenes", 7: "write"}


class StreamWorker(QThread):
    """非阻塞流式写作 / 精修线程（支持多场顺序自动连写 + 随时停止）。"""

    chunk = pyqtSignal(int, str)
    scene_done = pyqtSignal(int, str, str)
    all_done = pyqtSignal()
    failed = pyqtSignal(int, str)

    def __init__(
        self,
        session: Dict[str, Any],
        indices: List[int],
        *,
        mode: str = "generate",
        technique_id: str = "",
        instruction: str = "",
        parent=None,
    ):
        super().__init__(parent)
        self.session = dict(session)
        self.indices = indices
        self.mode = mode
        self.technique_id = technique_id
        self.instruction = instruction
        self._stop_flag = False

    def request_stop(self) -> None:
        self._stop_flag = True

    def run(self) -> None:
        scenes = ((self.session.get("choices") or {}).get("scenes") or {}).get("scenes") or []
        drafts = list(self.session.get("scenes_draft") or [])
        while len(drafts) < len(scenes):
            drafts.append(None)

        for idx in self.indices:
            if self._stop_flag:
                break
            try:
                cur_session = dict(self.session)
                cur_session["scenes_draft"] = drafts

                if self.mode == "polish":
                    full_text = stream_polish_scene(
                        cur_session,
                        idx,
                        lambda d, i=idx: self.chunk.emit(i, d),
                        technique_id=self.technique_id,
                        instruction=self.instruction,
                        should_stop=lambda: self._stop_flag,
                    )
                else:
                    full_text = stream_generate_scene(
                        cur_session,
                        idx,
                        lambda d, i=idx: self.chunk.emit(i, d),
                        instruction=self.instruction,
                        should_stop=lambda: self._stop_flag,
                    )

                if self._stop_flag:
                    break
                summary = summarize_scene(full_text, scenes[idx] if idx < len(scenes) else {})
                drafts[idx] = {
                    "scene_index": idx,
                    "title": scenes[idx].get("title", f"第 {idx+1} 场") if idx < len(scenes) else f"第 {idx+1} 场",
                    "content": full_text.strip(),
                    "summary": summary,
                    "word_count": len(full_text.replace(" ", "").replace("\n", "")),
                }
                self.session["scenes_draft"] = drafts
                self.scene_done.emit(idx, full_text.strip(), summary)
            except Exception as e:
                self.failed.emit(idx, str(e))
                break

        self.all_done.emit()


class StoryDirectorWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("短故事导演台 · StoryDirector（老白故事课 · 番茄/知乎万字短故事）")
        self.resize(1340, 840)
        self.setStyleSheet(APP_STYLESHEET)

        self.sessions: List[Dict[str, Any]] = get_sessions()
        self.active_session: Optional[Dict[str, Any]] = self.sessions[0] if self.sessions else None
        self.active_scene_idx = 0
        self.task_thread: Optional[AsyncTaskThread] = None
        self.stream_worker: Optional[StreamWorker] = None
        self.stream_buffer = ""

        self._build_ui()
        self._refresh_api_badge()
        self._refresh_session_list()
        self._render_workspace()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("RootBg")
        self.setCentralWidget(root)
        main_layout = QHBoxLayout(root)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(12)

        # ===== 左侧栏：项目列表 + API 状态 + 老白心法 =====
        sidebar = QWidget()
        sidebar.setFixedWidth(258)
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(10)

        brand_card = QFrame()
        brand_card.setObjectName("Card")
        bl = QVBoxLayout(brand_card)
        b_title = QLabel("🎬 短故事导演台")
        b_title.setStyleSheet("font-size:17px; font-weight:bold; color:#1f1c18;")
        b_sub = QLabel("你只管拍板 · 逐场生成万字短故事")
        b_sub.setStyleSheet("font-size:11px; color:#8f836d;")
        self.api_btn = QPushButton("配置 API Key")
        self.api_btn.setObjectName("SecondaryBtn")
        self.api_btn.clicked.connect(self._open_settings)
        bl.addWidget(b_title)
        bl.addWidget(b_sub)
        bl.addWidget(self.api_btn)
        sl.addWidget(brand_card)

        proj_card = QFrame()
        proj_card.setObjectName("Card")
        pl = QVBoxLayout(proj_card)
        pl_hdr = QHBoxLayout()
        pl_lbl = QLabel("我的故事项目")
        pl_lbl.setStyleSheet("font-weight:bold;")
        pl_hdr.addWidget(pl_lbl)
        pl_hdr.addStretch()
        new_z = QPushButton("+ 知乎")
        new_z.setObjectName("PrimaryBtn")
        new_z.setStyleSheet("padding:4px 8px; font-size:11px;")
        new_z.clicked.connect(lambda: self._new_session("zhihu"))
        new_f = QPushButton("+ 番茄")
        new_f.setObjectName("DarkBtn")
        new_f.setStyleSheet("padding:4px 8px; font-size:11px;")
        new_f.clicked.connect(lambda: self._new_session("fanqie"))
        pl_hdr.addWidget(new_z)
        pl_hdr.addWidget(new_f)
        pl.addLayout(pl_hdr)

        self.session_list = QListWidget()
        self.session_list.setStyleSheet("border:1px solid #ece8de; border-radius:8px; padding:4px;")
        self.session_list.currentRowChanged.connect(self._on_select_session_row)
        pl.addWidget(self.session_list, 1)

        del_btn = QPushButton("删除当前项目")
        del_btn.setObjectName("SecondaryBtn")
        del_btn.clicked.connect(self._delete_current_session)
        pl.addWidget(del_btn)
        sl.addWidget(proj_card, 1)

        tips_card = QFrame()
        tips_card.setObjectName("DarkCard")
        tl = QVBoxLayout(tips_card)
        t1 = QLabel("老白故事课 · 导演心法")
        t1.setStyleSheet("color:#ffa278; font-weight:bold; font-size:12px;")
        t2 = QLabel(
            "先让读者在乎，再往下摁、往上拔。\n"
            "① 立项五问 + 规定情境\n"
            "② 五拍脊柱 + ABCD 两次转折\n"
            "③ 两记重拳人物弧光\n"
            "④ 高潮倒推 + 三层同爆\n"
            "⑤ 九场施工 + 动作对白潜台词"
        )
        t2.setStyleSheet("color:#e5e0d5; font-size:11px; line-height:1.5;")
        t2.setWordWrap(True)
        tl.addWidget(t1)
        tl.addWidget(t2)
        sl.addWidget(tips_card)

        main_layout.addWidget(sidebar)

        # ===== 右侧主工作区 =====
        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(10)

        # 顶部 7 步导航条
        self.stepper_frame = QFrame()
        self.stepper_frame.setObjectName("Card")
        self.stepper_layout = QHBoxLayout(self.stepper_frame)
        self.stepper_layout.setContentsMargins(8, 8, 8, 8)
        self.stepper_layout.setSpacing(6)
        self.step_buttons: Dict[int, QPushButton] = {}
        for st in DIRECTOR_STEPS:
            btn = QPushButton(f"{st['step']}. {st['title']}")
            btn.clicked.connect(lambda _=False, n=st["step"]: self._jump_step(n))
            self.stepper_layout.addWidget(btn)
            self.step_buttons[st["step"]] = btn
        rl.addWidget(self.stepper_frame)

        # 主画布滚动容器
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setStyleSheet("background:transparent;")
        rl.addWidget(self.scroll, 1)

        # 底部状态条
        self.status_bar_lbl = QLabel("就绪：创建或选择一个项目开始指挥。")
        self.status_bar_lbl.setStyleSheet("color:#746854; font-size:12px; padding:2px 6px;")
        rl.addWidget(self.status_bar_lbl)

        main_layout.addWidget(right, 1)

    def _set_status(self, msg: str) -> None:
        self.status_bar_lbl.setText(msg)

    def _refresh_api_badge(self) -> None:
        cfg = get_config()
        if has_valid_api_key(cfg):
            self.api_btn.setText(f"● 已接入：{cfg.get('model', 'API')}")
            self.api_btn.setStyleSheet("background:#ecfdf5; border:1px solid #6ee7b7; color:#065f46; border-radius:8px; padding:6px 10px; font-weight:bold;")
        else:
            self.api_btn.setText("○ 演示模式 · 点击配置 Key")
            self.api_btn.setStyleSheet("background:#fffbeb; border:1px solid #fcd34d; color:#92400e; border-radius:8px; padding:6px 10px; font-weight:bold;")

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self)
        if dlg.exec_():
            self._refresh_api_badge()
            self._set_status("大模型配置已保存！")

    def _new_session(self, platform: str) -> None:
        s = create_session(platform=platform)
        self.sessions = get_sessions()
        self.active_session = s
        self._refresh_session_list()
        self._render_workspace()
        self._set_status(f"已新建「{'番茄' if platform == 'fanqie' else '知乎'}」项目，请先生成第 1 步故事核选项。")

    def _delete_current_session(self) -> None:
        if not self.active_session:
            return
        title = (self.active_session.get("choices", {}).get("seed") or {}).get("title") or self.active_session.get("title", "")
        if not confirm_delete(self, title):
            return
        delete_session(self.active_session["id"])
        self.sessions = get_sessions()
        self.active_session = self.sessions[0] if self.sessions else None
        self._refresh_session_list()
        self._render_workspace()

    def _refresh_session_list(self) -> None:
        self.session_list.blockSignals(True)
        self.session_list.clear()
        sel_row = -1
        for i, s in enumerate(self.sessions):
            title = (s.get("choices", {}).get("seed") or {}).get("title") or s.get("title", "未命名")
            plat = "番茄" if s.get("platform") == "fanqie" else "知乎"
            wc = sum(len((d.get("content") or "").replace(" ", "").replace("\n", "")) for d in (s.get("scenes_draft") or []) if isinstance(d, dict))
            sub = f"[{plat} · 第{s.get('current_step', 1)}/7步" + (f" · {wc}字" if wc else "") + "]"
            item = QListWidgetItem(f"{title}\n{sub}")
            self.session_list.addItem(item)
            if self.active_session and s["id"] == self.active_session["id"]:
                sel_row = i
        if sel_row >= 0:
            self.session_list.setCurrentRow(sel_row)
        self.session_list.blockSignals(False)

    def _on_select_session_row(self, row: int) -> None:
        if 0 <= row < len(self.sessions):
            self.active_session = self.sessions[row]
            self.active_scene_idx = 0
            self._render_workspace()

    def _save_active(self) -> None:
        if not self.active_session:
            return
        saved = upsert_session(self.active_session)
        self.active_session = saved
        self.sessions = get_sessions()
        self._refresh_session_list()

    def _jump_step(self, step_num: int) -> None:
        if not self.active_session:
            return
        if step_num == 7 and not ((self.active_session.get("choices") or {}).get("scenes") or {}).get("scenes"):
            QMessageBox.information(self, "提示", "请先在第 6 步生成并确认九场施工表。")
            return
        self.active_session["current_step"] = step_num
        self._save_active()
        self._render_workspace()

    def _update_stepper_styles(self) -> None:
        cur = self.active_session.get("current_step", 1) if self.active_session else 0
        choices = (self.active_session or {}).get("choices") or {}
        locked = bool((self.active_session or {}).get("framework_locked"))
        for st in DIRECTOR_STEPS:
            n = st["step"]
            btn = self.step_buttons[n]
            done = locked if n == 7 else bool(choices.get(st["id"]))
            if n == cur:
                btn.setStyleSheet("background:#f9531c; color:white; border:none; border-radius:8px; padding:7px 8px; font-weight:bold; font-size:12px;")
            elif done:
                btn.setStyleSheet("background:#ecfdf5; color:#065f46; border:1px solid #a7f3d0; border-radius:8px; padding:7px 8px; font-weight:bold; font-size:12px;")
            else:
                btn.setStyleSheet("background:#f5f3ee; color:#5d5243; border:1px solid #e2ddd2; border-radius:8px; padding:7px 8px; font-size:12px;")

    def _render_workspace(self) -> None:
        self._update_stepper_styles()
        if not self.active_session:
            self._render_welcome()
            return
        step = int(self.active_session.get("current_step") or 1)
        if step == 7:
            self._render_writer_step()
        else:
            self._render_choice_step(step)

    def _render_welcome(self) -> None:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.addStretch()
        card = QFrame()
        card.setObjectName("Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(40, 40, 40, 40)
        cl.setSpacing(14)

        h = QLabel("你的工作只负责拍板，每一步我都给你剧情选项")
        h.setAlignment(Qt.AlignCenter)
        h.setStyleSheet("font-size:22px; font-weight:bold; color:#1f1c18;")
        sub = QLabel(
            "内置《老白故事课 25 节实战学习笔记》完整决策流：抓核 → 立项五问 → 五拍/ABCD → 弧光 → 高潮倒推 → 九场施工表，"
            "最后按场流式生成 10,000–15,000 字番茄 / 知乎爆款短故事。\n原生支持 Google Gemini / DeepSeek 等 OpenAI 兼容接口，未填 Key 也可先跑演示模式！"
        )
        sub.setAlignment(Qt.AlignCenter)
        sub.setWordWrap(True)
        sub.setStyleSheet("color:#746854; font-size:13px;")

        brow = QHBoxLayout()
        brow.addStretch()
        bz = QPushButton("✨ 开写「知乎盐选」万字短故事")
        bz.setObjectName("PrimaryBtn")
        bz.setStyleSheet("padding:12px 24px; font-size:14px;")
        bz.clicked.connect(lambda: self._new_session("zhihu"))
        bf = QPushButton("🔥 开写「番茄爆款」万字短故事")
        bf.setObjectName("DarkBtn")
        bf.setStyleSheet("padding:12px 24px; font-size:14px;")
        bf.clicked.connect(lambda: self._new_session("fanqie"))
        brow.addWidget(bz)
        brow.addWidget(bf)
        brow.addStretch()

        cl.addWidget(h)
        cl.addWidget(sub)
        cl.addSpacing(8)
        cl.addLayout(brow)
        lay.addWidget(card)
        lay.addStretch()
        self.scroll.setWidget(page)

    def _run_generate_options(self, step_key: str, instruction: str = "") -> None:
        if not self.active_session:
            return
        self._set_status(f"正在生成第 {step_key} 步候选选项，请稍候…")
        session_snapshot = dict(self.active_session)
        self.task_thread = AsyncTaskThread(
            lambda: generate_step_options(session_snapshot, step_key, instruction=instruction),
            self,
        )
        self.task_thread.done.connect(lambda res, sk=step_key: self._on_options_ready(sk, res))
        self.task_thread.failed.connect(lambda err: self._on_task_error(f"生成选项失败：{err}"))
        self.task_thread.start()

    def _on_options_ready(self, step_key: str, res: Dict[str, Any]) -> None:
        if not self.active_session:
            return
        cache = dict(self.active_session.get("options_cache") or {})
        cache[step_key] = res
        self.active_session["options_cache"] = cache
        if step_key == "scenes" and res.get("options"):
            choices = dict(self.active_session.get("choices") or {})
            choices["scenes"] = res["options"][0]
            self.active_session["choices"] = choices
        self._save_active()
        self._render_workspace()
        mode_hint = "（演示模式）" if res.get("is_demo") else "（AI 实时生成）"
        self._set_status(f"已生成全新选项 {mode_hint}，请导演拍板！")

    def _on_task_error(self, msg: str) -> None:
        self._set_status(msg)
        QMessageBox.warning(self, "提示", msg)

    def _pick_option(self, step_key: str, option: Dict[str, Any], next_step: int) -> None:
        if not self.active_session:
            return
        choices = dict(self.active_session.get("choices") or {})
        choices[step_key] = option
        self.active_session["choices"] = choices
        if step_key == "seed" and option.get("title"):
            self.active_session["title"] = option["title"]
        self.active_session["current_step"] = next_step
        self._save_active()
        self._render_workspace()

        if next_step <= 6:
            nxt_key = STEP_KEYS[next_step]
            if not ((self.active_session.get("options_cache") or {}).get(nxt_key) or {}).get("options"):
                self._run_generate_options(nxt_key, "")

    def _render_choice_step(self, step: int) -> None:
        s = self.active_session
        step_key = STEP_KEYS[step]
        meta = DIRECTOR_STEPS[step - 1]
        cache = (s.get("options_cache") or {}).get(step_key) or {}
        options = cache.get("options") or []
        chosen = (s.get("choices") or {}).get(step_key)

        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setSpacing(12)

        # 顶部控制卡
        hdr_card = QFrame()
        hdr_card.setObjectName("Card")
        hl = QVBoxLayout(hdr_card)
        top_row = QHBoxLayout()
        title_box = QVBoxLayout()
        t_lbl = QLabel(f"第 {step} 步 · {meta['title']}（{meta['subtitle']}）")
        t_lbl.setStyleSheet("font-size:18px; font-weight:bold; color:#1f1c18;")
        title_box.addWidget(t_lbl)
        top_row.addLayout(title_box, 1)

        if step > 1:
            prev_btn = QPushButton("← 上一步")
            prev_btn.setObjectName("SecondaryBtn")
            prev_btn.clicked.connect(lambda: self._jump_step(step - 1))
            top_row.addWidget(prev_btn)

        gen_btn = QPushButton("换一批选项" if options else "生成选项供我选择")
        gen_btn.setObjectName("PrimaryBtn")
        gen_btn.clicked.connect(lambda: self._run_generate_options(step_key, self.cmd_input.text()))
        top_row.addWidget(gen_btn)
        hl.addLayout(top_row)

        # 第 1 步专属平台/字数/脑洞设置条
        if step == 1:
            cfg_row = QHBoxLayout()
            plat_cb = QComboBox()
            plat_cb.addItem("知乎盐选风（强代入/世情/悬疑）", "zhihu")
            plat_cb.addItem("番茄短故事风（快节奏/脑洞/强爽）", "fanqie")
            plat_cb.setCurrentIndex(1 if s.get("platform") == "fanqie" else 0)
            plat_cb.currentIndexChanged.connect(lambda idx: self._update_meta("platform", plat_cb.itemData(idx)))

            words_cb = QComboBox()
            for w in (10000, 12000, 15000):
                words_cb.addItem(f"目标 {w:,} 字", w)
            cur_w = int(s.get("target_words") or 12000)
            words_cb.setCurrentIndex({10000: 0, 12000: 1, 15000: 2}.get(cur_w, 1))
            words_cb.currentIndexChanged.connect(lambda idx: self._update_meta("target_words", words_cb.itemData(idx)))

            pov_cb = QComboBox()
            pov_cb.addItems(["第一人称「我」", "第三人称限制视角"])
            pov_cb.setCurrentText(s.get("pov") or "第一人称「我」")
            pov_cb.currentTextChanged.connect(lambda val: self._update_meta("pov", val))

            hint_edit = QLineEdit(s.get("genre_hints") or "")
            hint_edit.setPlaceholderText("想写的题材/关键词/白日梦脑洞（选填，留空自由发散）")
            hint_edit.textChanged.connect(lambda val: self._update_meta("genre_hints", val, save_now=False))
            hint_edit.editingFinished.connect(self._save_active)

            cfg_row.addWidget(plat_cb)
            cfg_row.addWidget(words_cb)
            cfg_row.addWidget(pov_cb)
            cfg_row.addWidget(hint_edit, 1)
            hl.addLayout(cfg_row)

        # 导演指挥指令栏
        cmd_row = QHBoxLayout()
        self.cmd_input = QLineEdit()
        self.cmd_input.setPlaceholderText("输入导演指挥意见（如：更狠辣一点 / 加亲情反转 / 对手换成亲妹妹）…")
        cmd_btn = QPushButton("按指令出方案")
        cmd_btn.setObjectName("DarkBtn")
        cmd_btn.clicked.connect(lambda: self._run_generate_options(step_key, self.cmd_input.text()))
        cmd_row.addWidget(self.cmd_input, 1)
        cmd_row.addWidget(cmd_btn)
        hl.addLayout(cmd_row)

        if cache.get("tip"):
            tip_lbl = QLabel(f"💡 {cache['tip']}")
            tip_lbl.setWordWrap(True)
            tip_lbl.setStyleSheet("background:#fffbeb; border:1px solid #f3d68b; border-radius:8px; padding:7px 10px; color:#78350f; font-size:12px;")
            hl.addWidget(tip_lbl)

        lay.addWidget(hdr_card)

        # 选项内容区
        if step == 6:
            self._render_scenes_board(lay)
        elif not options:
            empty = QFrame()
            empty.setObjectName("Card")
            el = QVBoxLayout(empty)
            el.setContentsMargins(30, 50, 30, 50)
            msg = QLabel("点击右上角「生成选项供我选择」，立刻为你端出差异化剧情方案！")
            msg.setAlignment(Qt.AlignCenter)
            msg.setStyleSheet("color:#8f836d;")
            go_btn = QPushButton("✨ 立即生成选项")
            go_btn.setObjectName("PrimaryBtn")
            go_btn.clicked.connect(lambda: self._run_generate_options(step_key, self.cmd_input.text()))
            el.addWidget(msg)
            el.addSpacing(8)
            el.addWidget(go_btn, alignment=Qt.AlignCenter)
            lay.addWidget(empty)
        else:
            for opt in options:
                is_sel = bool(chosen and chosen.get("id") == opt.get("id"))
                card = self._build_option_card(step, step_key, opt, is_sel)
                lay.addWidget(card)

        lay.addStretch()
        self.scroll.setWidget(page)

    def _update_meta(self, key: str, value: Any, save_now: bool = True) -> None:
        if not self.active_session:
            return
        self.active_session[key] = value
        if save_now:
            self._save_active()

    def _build_option_card(self, step: int, step_key: str, opt: Dict[str, Any], is_sel: bool) -> QFrame:
        card = QFrame()
        card.setObjectName("OptionCardSelected" if is_sel else "OptionCard")
        cl = QVBoxLayout(card)
        cl.setSpacing(8)

        head = QHBoxLayout()
        title_text = opt.get("title") or opt.get("label") or "方案"
        t = QLabel(title_text)
        t.setStyleSheet("font-size:15px; font-weight:bold; color:#ba280a;")
        t.setWordWrap(True)
        head.addWidget(t, 1)

        btn_text = "✓ 已选定 · 下一步" if is_sel else "拍板选这个 →"
        pick = QPushButton(btn_text)
        pick.setObjectName("SuccessBtn" if is_sel else "PrimaryBtn")
        pick.clicked.connect(lambda _=False, o=opt: self._pick_option(step_key, o, step + 1))
        head.addWidget(pick)
        cl.addLayout(head)

        if step == 1:
            html = (
                f"<b>[{opt.get('source_type','')}]</b> · <span style='color:#e0390c;'>{opt.get('hook_type','')}</span><br>"
                f"<b>故事核：</b>{opt.get('one_liner','')}<br>"
                f"<b>情绪卖点：</b>{opt.get('reader_emotion','')}<br>"
                f"<b>冲突种子：</b>{opt.get('conflict_seed','')}"
            )
            lbl = QLabel(html)
            lbl.setWordWrap(True)
            cl.addWidget(lbl)
        elif step == 2:
            fq = opt.get("five_questions") or {}
            lk = opt.get("likability") or {}
            tl = opt.get("three_layers") or {}
            html = (
                f"<b>① 主角：</b>{fq.get('protagonist','')}<br>"
                f"<b>② 目标：</b>{fq.get('goal','')}<br>"
                f"<b>③ 阻碍：</b>{fq.get('obstacle','')}<br>"
                f"<b>④ 代价：</b>{fq.get('stakes','')}<br>"
                f"<b>⑤ 为何现在：</b>{fq.get('why_now','')}<br>"
                f"<b>规定情境：</b>{opt.get('situation','')}<br>"
                f"<b>讨喜三招：</b>不公正({lk.get('injustice','')}) / 救猫咪({lk.get('save_the_cat','')}) / 本事({lk.get('competence','')})<br>"
                f"<b>中心问题三层：</b>事件[{tl.get('event','')}] ｜ 情感[{tl.get('emotion','')}] ｜ 精神[{tl.get('theme','')}]"
            )
            lbl = QLabel(html)
            lbl.setWordWrap(True)
            cl.addWidget(lbl)
        elif step == 3:
            desc = QLabel(opt.get("description", ""))
            desc.setWordWrap(True)
            cl.addWidget(desc)
            if opt.get("emotion_curve"):
                cl.addWidget(EmotionCurveWidget(opt["emotion_curve"]))
            abcd = opt.get("abcd") or {}
            beats_html = "<br>".join(f"• <b>{b.get('beat')}：</b>{b.get('content')}" for b in opt.get("five_beats") or [])
            html = (
                f"<b>五拍脊柱：</b><br>{beats_html}<br><br>"
                f"<b>起承转合 ABCD（两次成功转折）：</b><br>"
                f"{abcd.get('A','')}<br>{abcd.get('B','')}<br>"
                f"<span style='color:#ba280a;'><b>{abcd.get('C1','')}</b></span><br>"
                f"<span style='color:#be123c;'><b>{abcd.get('C2','')}</b></span><br>{abcd.get('D','')}<br>"
                f"<b>★ 付费卡点：</b>{opt.get('paywall_hint','')}"
            )
            lbl = QLabel(html)
            lbl.setWordWrap(True)
            cl.addWidget(lbl)
        elif step == 4:
            rows = "<br>".join(
                f"• <b>{r.get('dim')}：</b>{r.get('start')} → <span style='color:#059669;'>{r.get('end')}</span>（行动：{r.get('action')}）"
                for r in opt.get("table") or []
            )
            html = (
                f"<b>第一记重拳（旧信念裂）：</b>{opt.get('first_strike','')}<br>"
                f"<b>第二记重拳（新选择生）：</b>{opt.get('second_strike','')}<br>"
                f"<b>弧光对照：</b><br>{rows}<br>"
                f"<b>对手镜面：</b>{opt.get('opponent_mirror','')}<br>"
                f"<b>B 故事线：</b>{opt.get('b_story','')}"
            )
            lbl = QLabel(html)
            lbl.setWordWrap(True)
            cl.addWidget(lbl)
        elif step == 5:
            tl = opt.get("three_layers_explosion") or {}
            fps = "<br>".join(
                f"• <b>「{p.get('prop')}」</b> 埋：{p.get('plant')} → 收：{p.get('payoff')}"
                for p in opt.get("foreshadow_props") or []
            )
            html = (
                f"<b>调性：</b>{opt.get('tone','')} ｜ {opt.get('core_feeling','')}<br>"
                f"<b>压力与代价：</b>{opt.get('pressure_and_cost','')}<br>"
                f"<b>主角主动选择：</b>{opt.get('active_choice','')}<br>"
                f"<b>三层同爆：</b>事件[{tl.get('event','')}] ｜ 情感[{tl.get('emotion','')}] ｜ 精神[{tl.get('theme','')}]<br>"
                f"<b>伏笔道具核对表：</b><br>{fps}<br>"
                f"<b>信息差：</b>{opt.get('info_gap','')}<br>"
                f"<b>终场镜像：</b>{opt.get('ending_image','')}"
            )
            lbl = QLabel(html)
            lbl.setWordWrap(True)
            cl.addWidget(lbl)

        return card

    def _render_scenes_board(self, parent_lay: QVBoxLayout) -> None:
        scenes = ((self.active_session.get("choices") or {}).get("scenes") or {}).get("scenes") or []
        if not scenes:
            empty = QFrame()
            empty.setObjectName("Card")
            el = QVBoxLayout(empty)
            el.setContentsMargins(30, 40, 30, 40)
            go = QPushButton("✨ 生成九场施工表")
            go.setObjectName("PrimaryBtn")
            go.clicked.connect(lambda: self._run_generate_options("scenes", ""))
            el.addWidget(QLabel("还没有生成九场施工表"), alignment=Qt.AlignCenter)
            el.addWidget(go, alignment=Qt.AlignCenter)
            parent_lay.addWidget(empty)
            return

        total_w = sum(int(sc.get("target_words", 1300)) for sc in scenes)
        bar = QFrame()
        bar.setObjectName("TipBar")
        bl = QHBoxLayout(bar)
        bl.addWidget(QLabel(f"<b>九场施工表（{len(scenes)} 场）</b> ｜ 预计总字数：<b>{total_w:,}</b> 字 ｜ 每场起点价值 ≠ 终点价值"))
        bl.addStretch()
        lock_btn = QPushButton("🔒 确定框架 · 开始生成万字小说")
        lock_btn.setObjectName("PrimaryBtn")
        lock_btn.clicked.connect(self._lock_and_go_write)
        bl.addWidget(lock_btn)
        parent_lay.addWidget(bar)

        for idx, sc in enumerate(scenes):
            card = QFrame()
            card.setObjectName("OptionCardSelected" if any(k in (sc.get("tag") or "") for k in ("付费", "高潮", "谷底")) else "Card")
            cl = QVBoxLayout(card)
            head = QHBoxLayout()
            t = QLabel(f"<b>{sc.get('title')}</b>  <span style='color:#e0390c; font-size:11px;'>[{sc.get('tag','')}]</span>  <span style='color:#8f836d; font-size:11px;'>约{sc.get('target_words',1300)}字</span>")
            t.setWordWrap(True)
            head.addWidget(t, 1)
            alt_btn = QPushButton("换 3 种走法")
            alt_btn.setObjectName("SecondaryBtn")
            alt_btn.clicked.connect(lambda _=False, i=idx: self._open_scene_alts(i))
            edit_btn = QPushButton("微调")
            edit_btn.setObjectName("SecondaryBtn")
            edit_btn.clicked.connect(lambda _=False, i=idx: self._edit_scene(i))
            head.addWidget(alt_btn)
            head.addWidget(edit_btn)
            cl.addLayout(head)

            beats_str = " ｜ ".join(f"<b>{b.get('stage')}</b>:{b.get('action')}" for b in sc.get("beats") or [])
            info = QLabel(
                f"<b>人物：</b>{sc.get('characters','')} ｜ <b>想要：</b>{sc.get('want','')}<br>"
                f"<b>阻碍：</b>{sc.get('obstacle','')}<br>"
                f"<b>价值翻转：</b>{sc.get('start_value','')} → <b>{sc.get('end_value','')}</b><br>"
                f"<b>动作节拍：</b>{beats_str}<br>"
                f"<span style='color:#ba280a;'><b>场尾钩子：</b>{sc.get('hook','')}</span>"
            )
            info.setWordWrap(True)
            cl.addWidget(info)
            parent_lay.addWidget(card)

    def _edit_scene(self, idx: int) -> None:
        scenes = self.active_session["choices"]["scenes"]["scenes"]
        dlg = SceneEditDialog(scenes[idx], self)
        if dlg.exec_():
            scenes[idx] = dlg.scene
            self._save_active()
            self._render_workspace()
            self._set_status(f"第 {idx + 1} 场施工单已更新。")

    def _open_scene_alts(self, idx: int) -> None:
        self._set_status(f"正在为第 {idx + 1} 场生成 3 种备选走法…")
        snap = dict(self.active_session)
        self.task_thread = AsyncTaskThread(
            lambda: generate_step_options(snap, "6_scene", scene_index=idx),
            self,
        )
        self.task_thread.done.connect(lambda res, i=idx: self._show_alts_dialog(i, res))
        self.task_thread.failed.connect(lambda err: self._on_task_error(err))
        self.task_thread.start()

    def _show_alts_dialog(self, idx: int, res: Dict[str, Any]) -> None:
        dlg = SceneAlternativesDialog(idx, res, self)
        if dlg.exec_() and dlg.selected_scene:
            scenes = self.active_session["choices"]["scenes"]["scenes"]
            dlg.selected_scene["index"] = idx
            scenes[idx] = dlg.selected_scene
            self._save_active()
            self._render_workspace()
            self._set_status(f"已替换第 {idx + 1} 场为新走法！")

    def _lock_and_go_write(self) -> None:
        self.active_session["framework_locked"] = True
        self.active_session["current_step"] = 7
        self._save_active()
        self._render_workspace()
        self._set_status("框架已锁定！点击「一键逐场生成全篇」即可开始创作整篇万字小说。")

    # ==================== 第 7 步：流式写万字小说 + 精修 + 16 问体检 + 导出 ====================

    def _render_writer_step(self) -> None:
        s = self.active_session
        scenes = ((s.get("choices") or {}).get("scenes") or {}).get("scenes") or []
        drafts = s.get("scenes_draft") or []
        target = int(s.get("target_words") or 12000)
        total_wc = sum(len((d.get("content") or "").replace(" ", "").replace("\n", "")) for d in drafts if isinstance(d, dict))
        done_cnt = sum(1 for d in drafts if isinstance(d, dict) and len((d.get("content") or "").strip()) > 20)

        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setSpacing(10)

        # 顶部控制栏
        top_card = QFrame()
        top_card.setObjectName("Card")
        tl = QVBoxLayout(top_card)
        r1 = QHBoxLayout()
        title = (s.get("choices", {}).get("seed") or {}).get("title") or s.get("title", "原创短故事")
        t_lbl = QLabel(f"📖 {title}")
        t_lbl.setStyleSheet("font-size:17px; font-weight:bold;")
        r1.addWidget(t_lbl, 1)

        busy = self.stream_worker is not None and self.stream_worker.isRunning()
        if busy:
            stop_btn = QPushButton("■ 停止生成")
            stop_btn.setObjectName("DangerBtn")
            stop_btn.clicked.connect(self._stop_stream)
            r1.addWidget(stop_btn)
        else:
            auto_btn = QPushButton("▶ 一键逐场生成全篇" if done_cnt < len(scenes) else "全篇已生成完毕")
            auto_btn.setObjectName("PrimaryBtn")
            auto_btn.clicked.connect(self._generate_all_remaining)
            r1.addWidget(auto_btn)

        diag_btn = QPushButton("🩺 16问体检")
        diag_btn.setObjectName("SecondaryBtn")
        diag_btn.clicked.connect(self._run_diagnosis)
        copy_btn = QPushButton("复制全文")
        copy_btn.setObjectName("SecondaryBtn")
        copy_btn.clicked.connect(self._copy_full)
        exp_txt = QPushButton("导出 TXT")
        exp_txt.setObjectName("SecondaryBtn")
        exp_txt.clicked.connect(lambda: self._export_file("txt"))
        exp_md = QPushButton("导出 MD")
        exp_md.setObjectName("SecondaryBtn")
        exp_md.clicked.connect(lambda: self._export_file("md"))

        for b in (diag_btn, copy_btn, exp_txt, exp_md):
            r1.addWidget(b)
        tl.addLayout(r1)

        prog_row = QHBoxLayout()
        self.prog_bar = QProgressBar()
        self.prog_bar.setMaximum(max(1, target))
        self.prog_bar.setValue(min(target, total_wc))
        prog_lbl = QLabel(f"已完成 {done_cnt}/{len(scenes)} 场 ｜ 总字数：{total_wc:,} / {target:,} 字")
        prog_lbl.setStyleSheet("font-size:12px; color:#5d5243; font-weight:bold;")
        prog_row.addWidget(self.prog_bar, 1)
        prog_row.addWidget(prog_lbl)
        tl.addLayout(prog_row)
        lay.addWidget(top_card)

        # 中央分栏：左 9 场导航，右 正文编辑与精修
        splitter = QSplitter(Qt.Horizontal)

        nav_card = QFrame()
        nav_card.setObjectName("Card")
        nav_card.setMinimumWidth(220)
        nl = QVBoxLayout(nav_card)
        nl.addWidget(QLabel("<b>章节 / 场次导航</b>"))
        self.scene_nav = QListWidget()
        self.scene_nav.setStyleSheet("border:1px solid #ece8de; border-radius:8px;")
        for i, sc in enumerate(scenes):
            d = drafts[i] if i < len(drafts) and isinstance(drafts[i], dict) else None
            wc = len((d.get("content") or "").replace(" ", "").replace("\n", "")) if d else 0
            mark = "✓" if wc > 20 else "○"
            short = sc.get("title", "").split("：", 1)[-1]
            self.scene_nav.addItem(f"{mark} {i+1}. {short} ({wc}字)")
        self.scene_nav.setCurrentRow(min(self.active_scene_idx, max(0, len(scenes) - 1)))
        self.scene_nav.currentRowChanged.connect(self._on_pick_scene_nav)
        nl.addWidget(self.scene_nav, 1)
        splitter.addWidget(nav_card)

        ed_card = QFrame()
        ed_card.setObjectName("Card")
        el = QVBoxLayout(ed_card)
        cur_sc = scenes[self.active_scene_idx] if 0 <= self.active_scene_idx < len(scenes) else {}
        cur_d = drafts[self.active_scene_idx] if 0 <= self.active_scene_idx < len(drafts) and isinstance(drafts[self.active_scene_idx], dict) else None

        eh = QHBoxLayout()
        el_title = QLabel(f"<b>{cur_sc.get('title','')}</b>  <span style='color:#8f836d; font-size:11px;'>翻转：{cur_sc.get('start_value','')} → {cur_sc.get('end_value','')}</span>")
        el_title.setWordWrap(True)
        gen_one = QPushButton("重写本场" if cur_d and cur_d.get("content") else "生成本场正文")
        gen_one.setObjectName("PrimaryBtn")
        gen_one.clicked.connect(lambda: self._start_stream([self.active_scene_idx], mode="generate"))
        save_ed = QPushButton("保存手动修改")
        save_ed.setObjectName("SecondaryBtn")
        save_ed.clicked.connect(self._save_current_editor_text)
        eh.addWidget(el_title, 1)
        eh.addWidget(save_ed)
        eh.addWidget(gen_one)
        el.addLayout(eh)

        self.editor = QTextEdit()
        self.editor.setFont(QFont("Microsoft YaHei UI", 11))
        self.editor.setMinimumHeight(380)
        self.editor.setPlaceholderText("点击「生成本场正文」或上方「一键逐场生成全篇」开始流式创作…")
        self.editor.setPlainText((cur_d or {}).get("content", ""))
        el.addWidget(self.editor, 1)

        # 20 技快捷精修
        tech_lbl = QLabel("<b>老白 20 技快捷精修 / 导演指令：</b>")
        tech_lbl.setStyleSheet("font-size:12px; color:#5d5243;")
        el.addWidget(tech_lbl)
        trow = QHBoxLayout()
        for tech in POLISH_TECHNIQUES:
            tb = QPushButton(tech["label"])
            tb.setObjectName("SecondaryBtn")
            tb.setStyleSheet("padding:5px 8px; font-size:11px;")
            tb.clicked.connect(lambda _=False, tid=tech["id"]: self._start_stream([self.active_scene_idx], mode="polish", technique_id=tid))
            trow.addWidget(tb)
        el.addLayout(trow)

        irow = QHBoxLayout()
        self.polish_input = QLineEdit()
        self.polish_input.setPlaceholderText("输入本场导演指令（如：对手再写狠一点 / 加一段无对白动作戏 / 删心理说教）")
        pbtn = QPushButton("按指令精修本场")
        pbtn.setObjectName("DarkBtn")
        pbtn.clicked.connect(lambda: self._start_stream([self.active_scene_idx], mode="polish"))
        irow.addWidget(self.polish_input, 1)
        irow.addWidget(pbtn)
        el.addLayout(irow)

        splitter.addWidget(ed_card)
        splitter.setStretchFactor(1, 3)
        lay.addWidget(splitter, 1)

        self.scroll.setWidget(page)

    def _on_pick_scene_nav(self, row: int) -> None:
        if row < 0 or not self.active_session:
            return
        if self.stream_worker and self.stream_worker.isRunning():
            return
        self.active_scene_idx = row
        self._render_writer_step()

    def _save_current_editor_text(self) -> None:
        if not self.active_session:
            return
        text = self.editor.toPlainText()
        scenes = self.active_session["choices"]["scenes"]["scenes"]
        drafts = list(self.active_session.get("scenes_draft") or [])
        while len(drafts) < len(scenes):
            drafts.append(None)
        drafts[self.active_scene_idx] = {
            "scene_index": self.active_scene_idx,
            "title": scenes[self.active_scene_idx].get("title", ""),
            "content": text,
            "word_count": len(text.replace(" ", "").replace("\n", "")),
        }
        self.active_session["scenes_draft"] = drafts
        self._save_active()
        self._render_writer_step()
        self._set_status(f"第 {self.active_scene_idx + 1} 场修改已保存。")

    def _generate_all_remaining(self) -> None:
        scenes = ((self.active_session.get("choices") or {}).get("scenes") or {}).get("scenes") or []
        drafts = self.active_session.get("scenes_draft") or []
        pending = [
            i for i in range(len(scenes))
            if not (i < len(drafts) and isinstance(drafts[i], dict) and len((drafts[i].get("content") or "").strip()) > 60)
        ]
        if not pending:
            QMessageBox.information(self, "已完成", "全部 9 场均已生成完毕！你可以运行「16问体检」或导出全文。")
            return
        self._start_stream(pending, mode="generate")

    def _start_stream(self, indices: List[int], mode: str = "generate", technique_id: str = "") -> None:
        if self.stream_worker and self.stream_worker.isRunning():
            return
        instr = self.polish_input.text().strip() if hasattr(self, "polish_input") else ""
        self.stream_buffer = ""
        self.active_scene_idx = indices[0]
        self.stream_worker = StreamWorker(
            self.active_session,
            indices,
            mode=mode,
            technique_id=technique_id,
            instruction=instr,
            parent=self,
        )
        self.stream_worker.chunk.connect(self._on_stream_chunk)
        self.stream_worker.scene_done.connect(self._on_stream_scene_done)
        self.stream_worker.failed.connect(self._on_stream_failed)
        self.stream_worker.all_done.connect(self._on_stream_all_done)
        self._render_writer_step()
        self.editor.clear()
        self._set_status(f"正在流式{'精修' if mode == 'polish' else '生成'}第 {indices[0] + 1} 场…")
        self.stream_worker.start()

    def _stop_stream(self) -> None:
        if self.stream_worker and self.stream_worker.isRunning():
            self.stream_worker.request_stop()
            self._set_status("正在停止生成…")

    def _on_stream_chunk(self, idx: int, delta: str) -> None:
        if idx != self.active_scene_idx:
            self.active_scene_idx = idx
            self.stream_buffer = ""
            if hasattr(self, "editor"):
                self.editor.clear()
        self.stream_buffer += delta
        if hasattr(self, "editor"):
            self.editor.setPlainText(self.stream_buffer)
            sb = self.editor.verticalScrollBar()
            sb.setValue(sb.maximum())

    def _on_stream_scene_done(self, idx: int, full_text: str, summary: str) -> None:
        scenes = self.active_session["choices"]["scenes"]["scenes"]
        drafts = list(self.active_session.get("scenes_draft") or [])
        while len(drafts) < len(scenes):
            drafts.append(None)
        drafts[idx] = {
            "scene_index": idx,
            "title": scenes[idx].get("title", f"第 {idx+1} 场"),
            "content": full_text,
            "summary": summary,
            "word_count": len(full_text.replace(" ", "").replace("\n", "")),
        }
        self.active_session["scenes_draft"] = drafts
        self._save_active()
        self._set_status(f"第 {idx + 1} 场完成（{drafts[idx]['word_count']} 字）")

    def _on_stream_failed(self, idx: int, err: str) -> None:
        self._set_status(f"第 {idx + 1} 场失败：{err}")
        QMessageBox.warning(self, "生成失败", err)

    def _on_stream_all_done(self) -> None:
        self.stream_worker = None
        self._render_writer_step()
        self._set_status("生成队列已结束！建议点击「16问体检」检查结构与对白。")

    def _run_diagnosis(self) -> None:
        self._set_status("正在执行老白 16 问成稿体检…")
        snap = dict(self.active_session)
        self.task_thread = AsyncTaskThread(lambda: diagnose_draft(snap), self)
        self.task_thread.done.connect(self._on_diag_done)
        self.task_thread.failed.connect(lambda err: self._on_task_error(f"体检失败：{err}"))
        self.task_thread.start()

    def _on_diag_done(self, diag: Dict[str, Any]) -> None:
        self.active_session["diagnosis"] = diag
        self._save_active()
        self._set_status(f"16 问体检完成：{diag['total_score']}/{diag['max_score']} 分。")
        DiagnosisDialog(diag, self).exec_()

    def _build_full_text(self, fmt: str = "txt") -> str:
        s = self.active_session
        title = (s.get("choices", {}).get("seed") or {}).get("title") or s.get("title", "原创短故事")
        scenes = ((s.get("choices") or {}).get("scenes") or {}).get("scenes") or []
        drafts = s.get("scenes_draft") or []
        blocks = []
        for i, d in enumerate(drafts):
            if not isinstance(d, dict) or not (d.get("content") or "").strip():
                continue
            sc_name = scenes[i].get("title", "").split("：", 1)[-1] if i < len(scenes) else ""
            if fmt == "md":
                blocks.append(f"## {i+1:02d} · {sc_name}\n\n{d['content'].strip()}")
            else:
                blocks.append(f"{i+1:02d}\n\n{d['content'].strip()}")
        if fmt == "md":
            return f"# {title}\n\n" + "\n\n---\n\n".join(blocks)
        return f"{title}\n\n" + "\n\n\n".join(blocks)

    def _copy_full(self) -> None:
        txt = self._build_full_text("txt")
        QApplication.clipboard().setText(txt)
        self._set_status(f"已复制全篇到剪贴板（约 {len(txt.replace(' ','').replace(chr(10),'')):,} 字）。")

    def _export_file(self, fmt: str) -> None:
        title = ((self.active_session.get("choices", {}).get("seed") or {}).get("title") or "原创短故事").strip("《》")
        safe = "".join(c for c in title if c not in '\\/:*?"<>|') or "story"
        path, _ = QFileDialog.getSaveFileName(
            self,
            f"导出为 {fmt.upper()}",
            os.path.join(os.path.expanduser("~"), "Desktop", f"{safe}.{fmt}"),
            f"*.{fmt}",
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(self._build_full_text(fmt))
        self._set_status(f"已成功导出到：{path}")
        QMessageBox.information(self, "导出成功", f"已保存到：\n{path}")
