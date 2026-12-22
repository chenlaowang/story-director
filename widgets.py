"""PyQt5 自定义组件、样式表与弹窗（情绪曲线图、模型设置、单场备选走法、单场微调、16问体检）。"""

from typing import Any, Callable, Dict, List, Optional

from PyQt5.QtCore import QPointF, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from llm_client import has_valid_api_key, test_connection
from principles import LLM_PRESETS
from storage import get_config, save_config

APP_STYLESHEET = """
QMainWindow, QWidget#RootBg {
    background-color: #f8f7f4;
    color: #1f1c18;
    font-family: "Microsoft YaHei UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 13px;
}
QFrame#Card {
    background-color: #ffffff;
    border: 1px solid #e2ddd2;
    border-radius: 12px;
}
QFrame#OptionCard {
    background-color: #fbfaf7;
    border: 1px solid #dedad0;
    border-radius: 12px;
}
QFrame#OptionCardSelected {
    background-color: #fff5f0;
    border: 2px solid #f9531c;
    border-radius: 12px;
}
QFrame#DarkCard {
    background-color: #24201b;
    border-radius: 12px;
    color: #f5f3ee;
}
QFrame#TipBar {
    background-color: #fffbeb;
    border: 1px solid #f3d68b;
    border-radius: 8px;
}
QPushButton#PrimaryBtn {
    background-color: #f9531c;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: bold;
}
QPushButton#PrimaryBtn:hover { background-color: #e0390c; }
QPushButton#PrimaryBtn:disabled { background-color: #f3a68c; }
QPushButton#DarkBtn {
    background-color: #1f1c18;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: bold;
}
QPushButton#DarkBtn:hover { background-color: #3a342d; }
QPushButton#SecondaryBtn {
    background-color: #ffffff;
    color: #3d362d;
    border: 1px solid #d7d1c5;
    border-radius: 8px;
    padding: 6px 12px;
    font-weight: bold;
}
QPushButton#SecondaryBtn:hover { background-color: #f2efe9; }
QPushButton#DangerBtn {
    background-color: #dc2626;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: bold;
}
QPushButton#SuccessBtn {
    background-color: #059669;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: bold;
}
QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #ffffff;
    border: 1px solid #d7d1c5;
    border-radius: 8px;
    padding: 6px 10px;
    color: #1f1c18;
}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
    border: 1px solid #f9531c;
}
QProgressBar {
    border: none;
    border-radius: 6px;
    background-color: #eae6dc;
    text-align: center;
    height: 12px;
    font-size: 10px;
    color: #494035;
}
QProgressBar::chunk {
    background-color: #f9531c;
    border-radius: 6px;
}
"""


class AsyncTaskThread(QThread):
    """通用后台线程，避免请求 LLM 时卡住桌面界面。"""

    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, fn: Callable[[], Any], parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self) -> None:
        try:
            res = self._fn()
            self.done.emit(res)
        except Exception as e:
            self.failed.emit(str(e))


class EmotionCurveWidget(QWidget):
    """老白故事课 +/- 情绪曲线原生绘图组件。"""

    def __init__(self, data: List[Dict[str, Any]], parent=None):
        super().__init__(parent)
        self.data = data or []
        self.setMinimumHeight(138)
        self.setMaximumHeight(156)

    def paintEvent(self, _event) -> None:
        if not self.data:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        # 浅底圆角框
        painter.setBrush(QColor("#f5f3ee"))
        painter.setPen(QPen(QColor("#e2ddd2"), 1))
        painter.drawRoundedRect(1, 1, w - 2, h - 2, 10, 10)

        pad_x, pad_top, pad_bot = 42, 26, 26
        usable_w = max(40, w - pad_x * 2)
        usable_h = max(40, h - pad_top - pad_bot)
        zero_y = pad_top + usable_h / 2

        # 标题
        painter.setFont(QFont("Microsoft YaHei UI", 8, QFont.Bold))
        painter.setPen(QColor("#5d5243"))
        painter.drawText(12, 16, "情绪曲线（+盼望好转 / -危机承压 · 往下摁再往上拔）")

        # 零轴
        dash_pen = QPen(QColor("#c7c0b0"), 1, Qt.DashLine)
        painter.setPen(dash_pen)
        painter.drawLine(int(pad_x), int(zero_y), int(w - pad_x), int(zero_y))
        painter.setFont(QFont("Microsoft YaHei UI", 8))
        painter.setPen(QColor("#059669"))
        painter.drawText(10, int(pad_top + 6), "+好")
        painter.setPen(QColor("#8f836d"))
        painter.drawText(18, int(zero_y + 4), "0")
        painter.setPen(QColor("#e11d48"))
        painter.drawText(10, int(h - pad_bot), "-坏")

        n = len(self.data)
        pts: List[tuple] = []
        for i, item in enumerate(self.data):
            x = w / 2 if n == 1 else pad_x + (usable_w * i) / (n - 1)
            val = max(-100, min(100, float(item.get("value", 0))))
            y = zero_y - (val / 100.0) * (usable_h / 2)
            pts.append((QPointF(x, y), val, item.get("stage", ""), item.get("label", "")))

        path = QPainterPath(pts[0][0])
        for i in range(1, n):
            p0, p1 = pts[i - 1][0], pts[i][0]
            cx = (p0.x() + p1.x()) / 2
            path.cubicTo(cx, p0.y(), cx, p1.y(), p1.x(), p1.y())

        painter.setPen(QPen(QColor("#f9531c"), 2.5, Qt.SolidLine, Qt.RoundCap))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)

        painter.setFont(QFont("Microsoft YaHei UI", 8))
        for p, val, stage, label in pts:
            color = QColor("#e11d48") if val < 0 else QColor("#059669")
            painter.setPen(QPen(color, 2))
            painter.setBrush(QColor("#ffffff"))
            painter.drawEllipse(p, 4.2, 4.2)

            painter.setPen(color)
            ly = p.y() + 14 if val < 0 else p.y() - 7
            ly = max(24, min(h - 18, ly))
            painter.drawText(int(p.x() - 34), int(ly - 10), 68, 16, Qt.AlignCenter, str(label)[:6])

            painter.setPen(QColor("#746854"))
            painter.drawText(int(p.x() - 28), h - 18, 56, 15, Qt.AlignCenter, str(stage)[:4])


class SettingsDialog(QDialog):
    """大模型 API 设置弹窗（内置 Google Gemini / DeepSeek / Kimi 等一键预设）。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("大模型 API 配置（支持 Gemini / DeepSeek 等）")
        self.setMinimumWidth(560)
        self.cfg = get_config()
        self._test_thread: Optional[AsyncTaskThread] = None

        root = QVBoxLayout(self)
        root.setSpacing(12)

        hint = QLabel("密钥仅保存在本地 data/config.json（已在 .gitignore 中忽略，不会上传 GitHub）。\n不填 Key 也可直接用「演示模式」体验全部 7 步流程。")
        hint.setStyleSheet("color:#746854; background:#fffbeb; border:1px solid #f3d68b; border-radius:8px; padding:8px;")
        hint.setWordWrap(True)
        root.addWidget(hint)

        # 预设按钮区
        preset_lbl = QLabel("快捷选择模型平台：")
        preset_lbl.setStyleSheet("font-weight:bold;")
        root.addWidget(preset_lbl)

        grid = QGridLayout()
        grid.setSpacing(6)
        self.preset_btns = {}
        for i, p in enumerate(LLM_PRESETS):
            btn = QPushButton(p["name"])
            btn.setObjectName("SecondaryBtn")
            btn.clicked.connect(lambda _=False, preset=p: self._apply_preset(preset))
            grid.addWidget(btn, i // 3, i % 3)
            self.preset_btns[p["id"]] = btn
        root.addLayout(grid)

        form = QFormLayout()
        form.setSpacing(10)
        self.provider_edit = QLineEdit(self.cfg.get("provider", "gemini"))
        self.url_edit = QLineEdit(self.cfg.get("base_url", ""))
        self.url_edit.setPlaceholderText("https://generativelanguage.googleapis.com/v1beta/openai")
        self.model_edit = QLineEdit(self.cfg.get("model", "gemini-2.5-flash"))
        self.key_edit = QLineEdit(self.cfg.get("api_key", ""))
        self.key_edit.setEchoMode(QLineEdit.Password)
        self.key_edit.setPlaceholderText("AIza...（Gemini）或 sk-...（DeepSeek/OpenAI）")
        self.temp_spin = QDoubleSpinBox()
        self.temp_spin.setRange(0.1, 1.3)
        self.temp_spin.setSingleStep(0.1)
        self.temp_spin.setValue(float(self.cfg.get("temperature", 0.8)))

        form.addRow("API Base URL:", self.url_edit)
        form.addRow("模型名称 (Model):", self.model_edit)
        form.addRow("API Key:", self.key_edit)
        form.addRow("创意度 (Temperature):", self.temp_spin)
        root.addLayout(form)

        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        root.addWidget(self.status_lbl)

        btn_row = QHBoxLayout()
        self.test_btn = QPushButton("测试连接")
        self.test_btn.setObjectName("SecondaryBtn")
        self.test_btn.clicked.connect(self._on_test)
        btn_row.addWidget(self.test_btn)
        btn_row.addStretch()

        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("SecondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton("保存配置")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(save_btn)
        root.addLayout(btn_row)

    def _apply_preset(self, preset: Dict[str, str]) -> None:
        self.provider_edit.setText(preset["id"])
        if preset["base_url"]:
            self.url_edit.setText(preset["base_url"])
        if preset["default_model"]:
            self.model_edit.setText(preset["default_model"])
        self.status_lbl.setText(f"已填入 {preset['name']}：{preset['desc']}")
        self.status_lbl.setStyleSheet("color:#5d5243;")

    def _current_dict(self) -> Dict[str, Any]:
        return {
            "provider": self.provider_edit.text().strip() or "custom",
            "base_url": self.url_edit.text().strip(),
            "model": self.model_edit.text().strip(),
            "api_key": self.key_edit.text().strip(),
            "temperature": round(self.temp_spin.value(), 2),
        }

    def _on_test(self) -> None:
        cfg = self._current_dict()
        if not has_valid_api_key(cfg):
            self.status_lbl.setText("请先填写有效的 API Key 和 Base URL。")
            self.status_lbl.setStyleSheet("color:#dc2626;")
            return
        self.test_btn.setEnabled(False)
        self.status_lbl.setText("正在测试连接…")
        self.status_lbl.setStyleSheet("color:#5d5243;")
        self._test_thread = AsyncTaskThread(lambda: test_connection(cfg), self)
        self._test_thread.done.connect(self._on_test_ok)
        self._test_thread.failed.connect(self._on_test_err)
        self._test_thread.start()

    def _on_test_ok(self, reply: str) -> None:
        self.test_btn.setEnabled(True)
        self.status_lbl.setText(f"连接成功！模型回复：{reply}")
        self.status_lbl.setStyleSheet("color:#059669; font-weight:bold;")

    def _on_test_err(self, err: str) -> None:
        self.test_btn.setEnabled(True)
        self.status_lbl.setText(f"连接失败：{err}")
        self.status_lbl.setStyleSheet("color:#dc2626;")

    def _on_save(self) -> None:
        save_config(self._current_dict())
        self.accept()


class SceneEditDialog(QDialog):
    """单场施工单微调弹窗。"""

    def __init__(self, scene: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"微调 · {scene.get('title', '场景')}")
        self.setMinimumSize(560, 480)
        self.scene = dict(scene)

        root = QVBoxLayout(self)
        form = QFormLayout()
        self.title_e = QLineEdit(scene.get("title", ""))
        self.words_s = QSpinBox()
        self.words_s.setRange(500, 4000)
        self.words_s.setSingleStep(100)
        self.words_s.setValue(int(scene.get("target_words", 1300)))
        self.chars_e = QLineEdit(scene.get("characters", ""))
        self.want_e = QTextEdit(scene.get("want", ""))
        self.want_e.setMaximumHeight(64)
        self.obs_e = QTextEdit(scene.get("obstacle", ""))
        self.obs_e.setMaximumHeight(64)
        self.info_e = QTextEdit(scene.get("info_action", ""))
        self.info_e.setMaximumHeight(64)
        self.start_e = QLineEdit(scene.get("start_value", ""))
        self.end_e = QLineEdit(scene.get("end_value", ""))
        self.hook_e = QLineEdit(scene.get("hook", ""))

        form.addRow("场标题:", self.title_e)
        form.addRow("目标字数:", self.words_s)
        form.addRow("在场人物:", self.chars_e)
        form.addRow("主角想要:", self.want_e)
        form.addRow("阻碍对抗:", self.obs_e)
        form.addRow("动作/伏笔:", self.info_e)
        form.addRow("起点价值:", self.start_e)
        form.addRow("终点价值:", self.end_e)
        form.addRow("场尾钩子:", self.hook_e)
        root.addLayout(form)

        row = QHBoxLayout()
        row.addStretch()
        cancel = QPushButton("取消")
        cancel.setObjectName("SecondaryBtn")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("保存修改")
        ok.setObjectName("PrimaryBtn")
        ok.clicked.connect(self._save)
        row.addWidget(cancel)
        row.addWidget(ok)
        root.addLayout(row)

    def _save(self) -> None:
        self.scene.update({
            "title": self.title_e.text().strip(),
            "target_words": self.words_s.value(),
            "characters": self.chars_e.text().strip(),
            "want": self.want_e.toPlainText().strip(),
            "obstacle": self.obs_e.toPlainText().strip(),
            "info_action": self.info_e.toPlainText().strip(),
            "start_value": self.start_e.text().strip(),
            "end_value": self.end_e.text().strip(),
            "hook": self.hook_e.text().strip(),
        })
        self.accept()


class SceneAlternativesDialog(QDialog):
    """单场「换 3 种走法」选择弹窗。"""

    def __init__(self, scene_index: int, result: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"第 {scene_index + 1} 场 · 选择新剧情走法")
        self.setMinimumSize(680, 500)
        self.selected_scene: Optional[Dict[str, Any]] = None

        root = QVBoxLayout(self)
        if result.get("tip"):
            tip = QLabel(f"💡 {result['tip']}")
            tip.setStyleSheet("background:#fffbeb; border:1px solid #f3d68b; border-radius:8px; padding:8px; color:#78350f;")
            tip.setWordWrap(True)
            root.addWidget(tip)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setSpacing(10)

        for opt in result.get("options") or []:
            card = QFrame()
            card.setObjectName("OptionCard")
            cl = QVBoxLayout(card)
            head = QHBoxLayout()
            title = QLabel(opt.get("label") or opt.get("title", "备选走法"))
            title.setStyleSheet("font-weight:bold; color:#ba280a; font-size:14px;")
            pick = QPushButton("采用此走法")
            pick.setObjectName("PrimaryBtn")
            pick.clicked.connect(lambda _=False, o=opt: self._choose(o))
            head.addWidget(title)
            head.addStretch()
            head.addWidget(pick)
            cl.addLayout(head)

            body = QLabel(
                f"<b>想要：</b>{opt.get('want', '')}<br>"
                f"<b>阻碍：</b>{opt.get('obstacle', '')}<br>"
                f"<b>翻转：</b>{opt.get('start_value', '')} → <b>{opt.get('end_value', '')}</b><br>"
                f"<b>钩子：</b>{opt.get('hook', '')}"
            )
            body.setWordWrap(True)
            body.setStyleSheet("color:#494035; line-height:1.5;")
            cl.addWidget(body)
            lay.addWidget(card)

        lay.addStretch()
        scroll.setWidget(inner)
        root.addWidget(scroll)

    def _choose(self, opt: Dict[str, Any]) -> None:
        cleaned = {k: v for k, v in opt.items() if k not in ("id", "label")}
        self.selected_scene = cleaned
        self.accept()


class DiagnosisDialog(QDialog):
    """老白 16 问成稿体检报告弹窗。"""

    def __init__(self, diagnosis: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.setWindowTitle("老白故事课 · 16 问成稿体检报告")
        self.setMinimumSize(740, 560)

        root = QVBoxLayout(self)
        top = QFrame()
        top.setObjectName("TipBar")
        tl = QHBoxLayout(top)
        summary = QLabel(diagnosis.get("summary", ""))
        summary.setWordWrap(True)
        score_lbl = QLabel(f"{diagnosis.get('total_score', 0)} / {diagnosis.get('max_score', 32)}")
        score_lbl.setStyleSheet("font-size:22px; font-weight:bold; color:#f9531c;")
        tl.addWidget(summary, 1)
        tl.addWidget(score_lbl)
        root.addWidget(top)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        grid = QGridLayout(inner)
        grid.setSpacing(8)
        gmap = {"structure": "结构", "character": "人物", "prose": "文字"}
        for idx, item in enumerate(diagnosis.get("items") or []):
            card = QFrame()
            card.setObjectName("Card")
            cl = QVBoxLayout(card)
            sc = item.get("score", 1)
            color = "#059669" if sc == 2 else ("#b45309" if sc == 1 else "#dc2626")
            hdr = QLabel(f"<b>{item['id']}. {item['label']}</b> [{gmap.get(item.get('group'), '')}]  "
                         f"<span style='color:{color}; font-weight:bold;'>{sc}分</span>")
            note = QLabel(item.get("note", ""))
            note.setWordWrap(True)
            note.setStyleSheet("color:#5d5243; font-size:12px;")
            cl.addWidget(hdr)
            cl.addWidget(note)
            grid.addWidget(card, idx // 2, idx % 2)

        scroll.setWidget(inner)
        root.addWidget(scroll)

        close_btn = QPushButton("关闭")
        close_btn.setObjectName("SecondaryBtn")
        close_btn.clicked.connect(self.accept)
        root.addWidget(close_btn, alignment=Qt.AlignRight)


def confirm_delete(parent, title: str) -> bool:
    ret = QMessageBox.question(
        parent,
        "确认删除",
        f"确定要删除项目「{title}」吗？此操作无法撤销。",
        QMessageBox.Yes | QMessageBox.No,
        QMessageBox.No,
    )
    return ret == QMessageBox.Yes
