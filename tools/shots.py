# -*- coding: utf-8 -*-
"""六页批量渲染：python tools/shots.py [outdir] [WxH]"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication

out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".shots"
size = sys.argv[2] if len(sys.argv) > 2 else "1280x800"
W, H = (int(x) for x in size.split("x"))
out_dir.mkdir(parents=True, exist_ok=True)

app = QApplication(sys.argv[:1])
from theme import BASE_QSS, button_qss
app.setStyleSheet(BASE_QSS + button_qss())
from state import Store
from shell import MainWindow
from pages.home import HomePage
from pages.keil import KeilPage
from pages.packages import PackagesPage
from pages.driver import DriverPage
from pages.log import LogPage
from pages.settings import SettingsPage
from pages.tools import ToolsPage

st = Store(); st.refresh_env()
w = MainWindow(st); w.resize(W, H); w.show()
for cls in (HomePage, KeilPage, PackagesPage, DriverPage, LogPage, SettingsPage, ToolsPage):
    w.register(cls.key, cls(st, w))
for _ in range(8):
    app.processEvents()

for key in ("home", "keil", "packages", "driver", "log", "settings", "tools"):
    w.navigate(key)
    for _ in range(6):
        app.processEvents()
    pm = QPixmap(w.size())
    w.render(pm)
    f = out_dir / f"{key}.png"
    pm.save(str(f))
    print(f"saved {key:9s} {pm.width()}x{pm.height()} {f.stat().st_size} B")
