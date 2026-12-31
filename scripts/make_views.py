"""카메라 6대 화면을 한 장으로 모으고, 구성별로 쓰는 카메라를 표시한다. 사용법: make_views.py <화면 폴더> <출력.jpg>"""
import sys
from PIL import Image, ImageDraw, ImageFont
F = "/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf"
f = ImageFont.truetype(F, 19)
CAMS = [("cross_left_120fov", "왼쪽", "6대, 3대"), ("front_wide_120fov", "전방 광각", "6대, 3대, 1대"), ("cross_right_120fov", "오른쪽", "6대, 3대"),
        ("rear_left_70fov", "왼쪽 뒤", "6대"), ("front_tele_30fov", "전방 망원", "6대"), ("rear_right_70fov", "오른쪽 뒤", "6대")]
W, H, B = 480, 273, 36
im = Image.new("RGB", (W * 3 + 16, (H + B) * 2 + 8), "white"); d = ImageDraw.Draw(im)
for i, (c, name, use) in enumerate(CAMS):
    x, y = i % 3 * (W + 8), i // 3 * (H + B + 8)
    d.rectangle([x, y, x + W - 1, y + B - 1], fill="#222"); d.text((x + 10, y + B / 2), name, font=f, fill="white", anchor="lm")
    d.text((x + W - 10, y + B / 2), "쓰는 구성: " + use, font=f, fill="#ffd34d", anchor="rm")
    im.paste(Image.open(f"{sys.argv[1]}/camera_{c}.jpg").convert("RGB").resize((W, H)), (x, y + B))
im.save(sys.argv[2], quality=88)
