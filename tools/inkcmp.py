import sys
from PySide6.QtGui import QImage, QColor
def ink(path, box=None):
    im = QImage(path)
    if box: im = im.copy(*box)
    w,h = im.width(), im.height(); tot=0; n=0
    for y in range(0,h):
        for x in range(0,w):
            c = im.pixelColor(x,y)
            l = (c.red()*299 + c.green()*587 + c.blue()*114)//1000
            if l < 160: tot += (160-l); n += 1
    return tot, n
pairs = [('home','index'),('driver','drivers'),('log','log'),('settings','settings'),('keil','packages')]
for mine, ref in pairs:
    a = f'.shots/{mine}.png'
    b = f'.dsh-vision-toolkit/artifacts/design-{ref}-1280.png'
    ta,na = ink(a); tb,nb = ink(b)
    print(f'{mine:9s} 实现 ink={ta:9d} px={na:6d} | 设计 ink={tb:9d} px={nb:6d} | 比值 {ta/max(tb,1):.3f}')
