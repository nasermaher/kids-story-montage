"""يحوّل صور مجلد إلى PNG بمقاس A4 بالعرض (300dpi). يتطلب: pip install pillow"""
import argparse
from pathlib import Path
from PIL import Image, ImageOps

W, H, DPI = 3508, 2480, 300

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('src', type=Path)
ap.add_argument('dst', type=Path)
ap.add_argument('--wire-mm', type=float, default=0, help='هامش أبيض على الشمال للسلك')
ap.add_argument('--rotate', type=int, default=0, choices=[0, 90, 180, 270], help='تدوير عكس عقارب الساعة')
a = ap.parse_args()
if a.src.resolve() == a.dst.resolve():
    ap.error('مجلد الخرج يجب أن يختلف عن مجلد الدخل')
files = sorted(f for f in a.src.iterdir() if f.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp', '.tif', '.tiff'})
if len({f.stem for f in files}) != len(files):
    ap.error('ملفان بالاسم نفسه وامتدادين مختلفين')
a.dst.mkdir(parents=True, exist_ok=True)
left = round(a.wire_mm / 25.4 * DPI)
for f in files:
    im = ImageOps.exif_transpose(Image.open(f)).convert('RGBA').rotate(a.rotate, expand=True)
    scale = min((W - left) / im.width, H / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    page = Image.new('RGB', (W, H), 'white')
    page.paste(im, (left + (W - left - im.width) // 2, (H - im.height) // 2), im)
    page.save(a.dst / f'{f.stem}.png', dpi=(DPI, DPI))
    print(f.name, f'-> {f.stem}.png' + (f'  تنبيه: كُبّرت {scale:.2f}x، الدقة الأصلية أقل من 300dpi' if scale > 1.05 else ''))
print(f'{len(files)} صفحة')
