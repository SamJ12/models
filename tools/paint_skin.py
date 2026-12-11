import cv2, numpy as np
for name in ['02_torso','03_arms','04_legs']:
    im = cv2.imread(f'textures/Lucia_v2_original/{name}.png')
    w = im.shape[1]; s = w / 1024
    a = cv2.bilateralFilter(im, int(7*s)|1, 30, 7*s)          # drop pores / photo noise
    a = cv2.xphoto.oilPainting(a, max(2, int(4*s)), 8)        # small brush strokes
    a = cv2.bilateralFilter(a, int(5*s)|1, 20, 5*s)
    # warm tan, a touch more saturated, like the painted face
    hsv = cv2.cvtColor(a, cv2.COLOR_BGR2HSV).astype(np.float32); hsv[...,1] *= 1.12
    a = cv2.cvtColor(np.clip(hsv,0,255).astype(np.uint8), cv2.COLOR_HSV2BGR)
    cv2.imwrite(f'textures/Lucia_toon_V1/{name}.png', a)
