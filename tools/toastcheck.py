import sys; sys.path.insert(0,'src')
from PySide6.QtCore import QSize
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication
from theme import BASE_QSS, button_qss
from state import Store
from shell import MainWindow
from pages.home import HomePage
from pages.keil import KeilPage
from pages.packages import PackagesPage
from pages.driver import DriverPage
from pages.log import LogPage
from pages.settings import SettingsPage
from pages.tools import ToolsPage
app=QApplication([]); app.setStyleSheet(BASE_QSS+button_qss())
st=Store(); st.refresh_env()
w=MainWindow(st); w.resize(1280,800); w.show()
for cls in (HomePage,KeilPage,PackagesPage,DriverPage,LogPage,SettingsPage,ToolsPage):
    w.register(cls.key, cls(st,w))
for _ in range(6): app.processEvents()
w.navigate('home')
for _ in range(4): app.processEvents()
from widgets import Toast
t=w.toast
print('toast parent', type(t.parent()).__name__)
t.pop("已复制 38 条日志到剪贴板", "ok")
for _ in range(4): app.processEvents()
print('toast visible', t.isVisible(), 'geom', t.geometry(), 'size', t.size())
pm=QPixmap(w.size()); w.render(pm); pm.save('.shots/_toast.png')
# 逐像素看右下角有没有深色块
from PySide6.QtGui import QImage
im=pm.toImage()
dark=0
for y in range(t.y(), t.y()+t.height()):
    for x in range(t.x(), t.x()+t.width()):
        c=im.pixelColor(x,y)
        if c.red()<40 and c.green()<45: dark+=1
print('toast 区域内深色像素', dark, '/', t.width()*t.height())
