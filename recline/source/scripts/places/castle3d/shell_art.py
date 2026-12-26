"""Paints the odd stones (white, holed, orange) out of the wall scan, so that nobody sees it repeat."""
import cv2
import numpy as np

import place  # noqa: F401
import m3

S = [((398, 670), (54, 68), (500, 600)), ((744, 742), (84, 50), (676, 686)), ((464, 203), (102, 56), (480, 264)), ((0, 6), (116, 58), (330, 8)), ((872, 8), (128, 56), (500, 6)),
     ((692, 8), (172, 56), (500, 6)), ((124, 8), (84, 100), (398, 82)), ((210, 8), (96, 100), (590, 100)), ((48, 112), (258, 90), (368, 370)), ((0, 70), (112, 36), (330, 14)),
     ((314, 66), (60, 130), (270, 684)), ((0, 114), (38, 86), (620, 110)), ((985, 114), (15, 86), (640, 110)), ((802, 212), (120, 38), (700, 272)), ((76, 414), (128, 30), (700, 275)), ((985, 70), (15, 36), (640, 90))]
for n in ('diff', 'nor', 'rough'):
    a = cv2.imread(f'{m3.ASSETS}/tex/stone_brick_wall_001/{n}.jpg').astype('f4')
    k = a.shape[0] / 1000
    b = a.copy()
    for (x, y), (w, h), (u, v) in S:
        x, y, w, h, u, v = (int(q * k) for q in (x, y, w, h, u, v))
        m = np.zeros((h, w), 'f4')
        e = int(7 * k)
        m[0 if y == 0 else e:h - e, 0 if x == 0 else e:w if x + w >= a.shape[1] - 2 else w - e] = 1
        m = cv2.GaussianBlur(m, (0, 0), 3 * k)[..., None]
        b[y:y + h, x:x + w] = b[y:y + h, x:x + w] * (1 - m) + a[v:v + h, u:u + w] * m
    cv2.imwrite(f'{m3.OWN}/ashlar/{n}.png', cv2.resize(b, (1024, 1024), interpolation=cv2.INTER_AREA))
