import sys, shutil, os
_CFG = os.path.join(os.environ['APPDATA'], 'KeilTool', 'config.json')
_CFG_BAK = _CFG + '.bak_verify'
if os.path.exists(_CFG): shutil.copy2(_CFG, _CFG_BAK)
sys.path.insert(0,'src')
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QPushButton
from state import Store
from shell import MainWindow
from theme import BASE_QSS, button_qss
from pages.home import HomePage
from pages.keil import KeilPage
from pages.packages import PackagesPage
from pages.driver import DriverPage
from pages.log import LogPage
from pages.settings import SettingsPage
from pages.tools import ToolsPage
import core

calls=[]
core.open_path=lambda p: (calls.append(('open_path',str(p))), core.RunResult(True,'已打开'))[1]
core.run_plain=lambda p,params="": (calls.append(('run_plain',str(p))), core.RunResult(True,'已启动'))[1]
core.run_elevated=lambda p,params="",wait=True: (calls.append(('run_elevated',str(p))), core.RunResult(False,'stub'))[1]
core.run_shell=lambda p: (calls.append(('run_shell',str(p))), core.RunResult(True,'已交给系统'))[1]
core.open_url=lambda u: (calls.append(('open_url',str(u))), core.RunResult(True,'已打开'))[1]
QFileDialog.getExistingDirectory=staticmethod(lambda *a,**k:(calls.append(('dialog','')), "D:\\tmp")[1])
QFileDialog.getSaveFileName=staticmethod(lambda *a,**k:(calls.append(('dialog_save','')), ("", ""))[1])
for n in ("information","warning","question","critical"):
    setattr(QMessageBox, n, staticmethod(lambda *a,**k: 0))
app=QApplication([]); app.setStyleSheet(BASE_QSS+button_qss())
st=Store(); st.refresh_env()
w=MainWindow(st); w.resize(1280,800); w.show()
for cls in (HomePage,KeilPage,PackagesPage,DriverPage,LogPage,SettingsPage,ToolsPage):
    w.register(cls.key, cls(st,w))
for _ in range(6): app.processEvents()
SKIP={'开始安装','下载','安装所选','全选已下载','校验完整性','网页',
      '器件检索','包检索','打开器件检索','恢复默认','打开数据目录'}
toasts=[]
w.toast.pop=lambda t,k,h=2800: toasts.append(t)

for key in ('home','keil','packages','driver','log','settings','tools'):
    w.navigate(key)
    for _ in range(5): app.processEvents()
    pg=w.pages[key]
    btns=[b for b in pg.findChildren(QPushButton) if b.isVisible()]
    seen={}
    print(f'== {key} ({len(btns)} 可见按钮)')
    for b in btns:
        t=b.text().strip()
        if t in SKIP: print(f'   -  {t}: 跳过'); continue
        w.navigate(key)
        for _ in range(4): app.processEvents()
        cand=[x for x in w.pages[key].findChildren(QPushButton) if x.isVisible() and x.text().strip()==t]
        k0=seen.get(t,0); seen[t]=k0+1
        if k0>=len(cand): print(f'   ?  {t}: 无第 {k0} 个'); continue
        target=cand[k0]
        st.busy=False; n_log=len(st.logs); calls.clear(); toasts.clear()
        clip=app.clipboard().text(); page0=w.current
        try: target.click()
        except Exception as e: print(f'   !  {t}: EXC {e}'); continue
        for _ in range(4): app.processEvents()
        eff=[]
        if len(st.logs)>n_log: eff.append(f'log+{len(st.logs)-n_log}')
        if calls: eff.append(calls[0][0]+':'+calls[0][1].split('\\')[-1])
        if toasts: eff.append('toast「'+toasts[-1][:26]+'」')
        if app.clipboard().text()!=clip: eff.append('clipboard')
        if w.current!=page0: eff.append(f'nav->{w.current}')
        print(f'   {"OK " if eff else "!! "} {t:18s} -> {", ".join(eff) if eff else "★无任何可见反馈"}')

if os.path.exists(_CFG_BAK): shutil.copy2(_CFG_BAK, _CFG); os.remove(_CFG_BAK)
print('config 已还原')

