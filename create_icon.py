"""
create_icon.py
==============
Creates Smart School System desktop icon using only Pillow.
No cairosvg / cairo C library needed.

Requirements:
    pip install pillow pywin32

Usage:
    python "create_icon (1).py"
"""

import os, sys, struct, zlib, io

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Run:  pip install pillow  then try again.")

# ── draw the icon in pure Pillow ──────────────────────────────────────────────
SIZE = 256

def draw_icon(size=SIZE):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size / 256  # scale factor

    def r(x, y, w, h, fill, radius=0):
        if radius:
            d.rounded_rectangle([x*s, y*s, (x+w)*s, (y+h)*s], radius=radius*s, fill=fill)
        else:
            d.rectangle([x*s, y*s, (x+w)*s, (y+h)*s], fill=fill)

    def c(cx, cy, rad, fill):
        d.ellipse([(cx-rad)*s, (cy-rad)*s, (cx+rad)*s, (cy+rad)*s], fill=fill)

    def poly(points, fill):
        d.polygon([(x*s, y*s) for x,y in points], fill=fill)

    # Sky
    r(0, 0, 256, 256, (227, 242, 253, 255))
    # Ground
    r(0, 175, 256, 81, (129, 199, 132, 255))
    r(0, 175, 256, 7,  (102, 187, 106, 255))

    # Sun
    c(34, 30, 16, (253, 216, 53, 255))
    # Sun rays
    for pts in [((34,10),(34,4)), ((34,51),(34,57)), ((13,30),(7,30)),
                ((55,30),(61,30)), ((20,16),(16,12)), ((49,44),(53,48)),
                ((49,16),(53,12)), ((20,44),(16,48))]:
        d.line([(x*s,y*s) for x,y in pts], fill=(253,216,53,255), width=max(1,int(1.5*s)))

    # Clouds
    for (cx,cy,rx,ry) in [(98,26,21,11),(113,22,16,9),(85,25,13,8),
                           (196,34,17,8),(209,30,13,8),(185,33,11,7)]:
        d.ellipse([(cx-rx)*s,(cy-ry)*s,(cx+rx)*s,(cy+ry)*s], fill=(255,255,255,255))

    # Trees left
    r(31, 148, 5, 27, (109, 76, 65, 255))
    c(33, 140, 14, (56, 142, 60, 255))
    c(26, 146, 11, (67, 160, 71, 255))
    c(41, 145, 10, (67, 160, 71, 255))

    # Trees right
    r(220, 148, 5, 27, (109, 76, 65, 255))
    c(222, 140, 14, (56, 142, 60, 255))
    c(215, 146, 11, (67, 160, 71, 255))
    c(229, 145, 10, (67, 160, 71, 255))

    # Building body
    r(53, 76, 150, 100, (255, 245, 157, 255))

    # Roof
    poly([(45,76),(128,38),(211,76)], (229, 57, 53, 255))

    # Flag pole
    d.line([(128*s,38*s),(128*s,22*s)], fill=(100,100,100,255), width=max(1,int(1.5*s)))
    r(128, 22, 13, 8, (33, 150, 243, 255))

    # Windows left
    r(64, 91, 26, 23, (179, 229, 252, 255), radius=2)
    d.line([(77*s,91*s),(77*s,114*s)], fill=(144,202,249,255), width=max(1,int(s)))
    d.line([(64*s,102*s),(90*s,102*s)], fill=(144,202,249,255), width=max(1,int(s)))

    # Windows right
    r(166, 91, 26, 23, (179, 229, 252, 255), radius=2)
    d.line([(179*s,91*s),(179*s,114*s)], fill=(144,202,249,255), width=max(1,int(s)))
    d.line([(166*s,102*s),(192*s,102*s)], fill=(144,202,249,255), width=max(1,int(s)))

    # Door
    r(111, 132, 34, 44, (121, 85, 72, 255), radius=3)
    r(111, 132, 17, 44, (141, 110, 99, 255))
    c(126, 156, 2, (255, 213, 79, 255))
    c(131, 156, 2, (255, 213, 79, 255))

    # School sign
    r(86, 121, 84, 14, (33, 150, 243, 255), radius=2)
    try:
        font = ImageFont.truetype("arial.ttf", int(8*s))
    except:
        font = ImageFont.load_default()
    d.text((128*s, 128*s), "SMART SCHOOL", fill=(255,255,255,255),
           font=font, anchor="mm")

    # Steps
    r(103, 174, 50, 4,  (189,189,189,255), radius=1)
    r(107, 170, 42, 4,  (209,209,209,255), radius=1)

    # Walkway
    r(115, 175, 26, 81, (224,224,224,255))

    # Child left (boy)
    r(63, 194, 12, 19, (33,150,243,255), radius=3)
    r(66, 193, 6, 12, (21,101,192,255), radius=2)
    c(69, 188, 7, (255,204,128,255))
    d.ellipse([(64*s,182*s),(74*s,187*s)], fill=(93,64,55,255))
    c(67, 196, 2, (93,64,55,255))
    c(72, 196, 2, (93,64,55,255))

    # Child right (girl)
    r(181, 194, 12, 19, (233,30,99,255), radius=3)
    c(187, 188, 7, (255,204,128,255))
    d.ellipse([(182*s,182*s),(192*s,187*s)], fill=(255,160,0,255))
    c(185, 196, 2, (93,64,55,255))
    c(190, 196, 2, (93,64,55,255))
    # book
    r(193, 196, 8, 11, (123,31,162,255), radius=1)

    return img

# ── generate sizes and save .ico ──────────────────────────────────────────────
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
ICO_PATH = os.path.join(OUT_DIR, "smart_school.ico")
PNG_PATH = os.path.join(OUT_DIR, "smart_school.png")

print("Drawing icon...")
sizes = [16, 32, 48, 64, 128, 256]
images = [draw_icon(s) for s in sizes]

# Save PNG (largest)
images[-1].save(PNG_PATH)
print(f"  PNG saved: {PNG_PATH}")

# Save ICO (multi-size)
images[0].save(
    ICO_PATH,
    format="ICO",
    sizes=[(s,s) for s in sizes],
    append_images=images[1:]
)
print(f"  ICO saved: {ICO_PATH}")

# ── apply to Desktop shortcut ─────────────────────────────────────────────────
try:
    import win32com.client
    shell = win32com.client.Dispatch("WScript.Shell")
    desktop = shell.SpecialFolders("Desktop")
    lnk_path = os.path.join(desktop, "Smart School System.lnk")

    # Create shortcut if it doesn't exist
    shortcut = shell.CreateShortcut(lnk_path)
    if not shortcut.TargetPath:
        # point to run.py or the project folder
        project = os.path.dirname(OUT_DIR) if OUT_DIR.endswith("school_managment") else OUT_DIR
        shortcut.TargetPath = os.path.join(project, "school_managment", "run.py")
        shortcut.WorkingDirectory = os.path.join(project, "school_managment")
    shortcut.IconLocation = ICO_PATH
    shortcut.save()
    print("\n  Desktop shortcut icon updated!")
except Exception as e:
    print(f"\n  Could not update shortcut automatically: {e}")
    print(f"  Manually: Right-click shortcut → Properties → Change Icon → {ICO_PATH}")

print("\n" + "="*50)
print("  Done! Right-click Desktop → Refresh to see it.")
print("="*50)
input("\nPress Enter to exit...")
