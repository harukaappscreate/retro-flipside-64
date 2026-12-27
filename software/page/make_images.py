#!/usr/bin/env python3
"""Cuts the board out of KiCad's 3D pictures for the page: make_images.py FRONT.png BACK.png ../../docs
Both get the same frame: the 108 x 138 mm of the board and 3 mm more on every side.
Copyright (c) 2026 haruka_apps. MIT License."""
import sys, numpy as np, cv2
W, H, M = 108.0, 138.0, 3.0
def cut(src, out, back):
    im = cv2.imread(src, cv2.IMREAD_COLOR); lit = im.max(2) > 6; h, w = lit.shape
    # left and right edge in the lower half, bottom edge in the middle: nothing sticks out there
    row = lit[int(h * .55):int(h * .75)]; x0 = np.median(row.argmax(1)); x1 = w - np.median(row[:, ::-1].argmax(1))
    col = lit[:, int(w * .4):int(w * .6)]; y1 = h - np.median(col[::-1].argmax(0)); s = (x1 - x0) / W; y0 = y1 - H * s
    k = 14.0                                                    # pixels per mm of the result
    A = np.array([[k / s, 0, M * k - x0 * k / s], [0, k / s, M * k - y0 * k / s]]); size = (round((W + 2 * M) * k), round((H + 2 * M) * k))
    o = cv2.warpAffine(im, A, size, flags=cv2.INTER_AREA)
    # alpha: the rounded board without its four holes, and the USB-C socket
    a = np.zeros((size[1] * 2, size[0] * 2), np.uint8); p = lambda v: round((v + M) * k * 2)
    cv2.rectangle(a, (p(3), p(0)), (p(W - 3), p(H)), 255, -1); cv2.rectangle(a, (p(0), p(3)), (p(W), p(H - 3)), 255, -1)
    for x in (3, W - 3):
        for y in (3, H - 3): cv2.circle(a, (p(x), p(y)), round(3 * k * 2), 255, -1)
    if not back: cv2.rectangle(a, (p(49.3), p(-.35)), (p(58.7), p(3)), 255, -1)
    for x in (5, W - 5):
        for y in (5, H - 5): cv2.circle(a, (p(x), p(y)), round(1.6 * k * 2), 0, -1)
    a = cv2.resize(a, size, interpolation=cv2.INTER_AREA)
    cv2.imwrite(out, np.dstack([o, a]), [cv2.IMWRITE_WEBP_QUALITY, 88 if not back else 92]); print(out, size, '%.3f px/mm in the picture, top edge at %.1f' % (s, y0))
f, b, d = sys.argv[1:]
cut(f, d + '/board.webp', False); cut(b, d + '/back.webp', True)
