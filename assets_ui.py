import os
from PIL import Image, ImageDraw
import customtkinter as ctk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_FILENAME = "WhatsApp Image 2026-11-17 at 13.47.48.jpeg"

NAVY = "#0F294A"
ORANGE = "#F97316"
YELLOW_TOOL = "#FACC15"
DARK_GREY = "#1E293B"
SILVER = "#CBD5E1"


def get_official_logo(size=(220, 62)):
    """Memuat langsung file logo resmi OmniTool dan memotong margin putih berlebih."""
    logo_path = os.path.join(BASE_DIR, LOGO_FILENAME)
    if os.path.exists(logo_path):
        img = Image.open(logo_path).convert("RGBA")
        # Crop otomatis area kosong putih di pinggir gambar agar logo proporsional
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        diff = Image.eval(Image.blend(img, bg, 0.0), lambda x: x)
        gray = img.convert("L")
        bbox = gray.point(lambda p: 255 if p < 245 else 0).getbbox()
        if bbox:
            pad = 12
            x1 = max(0, bbox[0] - pad)
            y1 = max(0, bbox[1] - pad)
            x2 = min(img.width, bbox[2] + pad)
            y2 = min(img.height, bbox[3] + pad)
            img = img.crop((x1, y1, x2, y2))

        # Ubah background putih logo menjadi transparan halus
        datas = img.getdata()
        new_data = []
        for item in datas:
            if item[0] > 245 and item[1] > 245 and item[2] > 245:
                new_data.append((255, 255, 255, 0))
            else:
                new_data.append(item)
        img.putdata(new_data)

        # Jaga rasio aspek gambar agar tidak gepeng
        aspect = img.width / img.height
        target_h = size[1]
        target_w = int(target_h * aspect)
        if target_w > size[0]:
            target_w = size[0]
            target_h = int(target_w / aspect)

        img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
        return ctk.CTkImage(light_image=img, dark_image=img, size=(target_w, target_h))

    return None


def create_banner_image(width=440, height=130):
    """Banner Promo Oranye-Biru diagonal dengan ilustrasi Bor, Circular Saw & Tangga sesuai PDF."""
    img = Image.new("RGBA", (width, height), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([0, 0, width, height], radius=18, fill=ORANGE)
    draw.polygon([(width * 0.50, height), (width * 0.70, 0), (width, 0), (width, height)], fill="#0B5ED7")

    # Ilustrasi Bor Kuning
    bx, by = int(width * 0.55), 34
    draw.rounded_rectangle([bx, by, bx + 46, by + 20], radius=6, fill=YELLOW_TOOL, outline=DARK_GREY, width=2)
    draw.rectangle([bx - 12, by + 6, bx, by + 14], fill="#475569")
    draw.line([bx - 22, by + 10, bx - 12, by + 10], fill="white", width=3)
    draw.polygon([(bx + 14, by + 20), (bx + 26, by + 20), (bx + 20, by + 46), (bx + 9, by + 46)], fill=YELLOW_TOOL)
    draw.rounded_rectangle([bx + 4, by + 44, bx + 30, by + 54], radius=3, fill=DARK_GREY)

    # Ilustrasi Circular Saw di tengah bawah
    sx, sy = int(width * 0.68), 64
    draw.pieslice([sx, sy, sx + 44, sy + 44], start=180, end=360, fill="#CBD5E1", outline=DARK_GREY, width=2)
    draw.ellipse([sx + 10, sy + 12, sx + 34, sy + 36], fill="white", outline="#64748B", width=2)

    # Ilustrasi Tangga Aluminium di kanan
    lx = int(width * 0.82)
    draw.line([lx + 14, 18, lx, 110], fill="#E2E8F0", width=4)
    draw.line([lx + 18, 18, lx + 34, 110], fill="#94A3B8", width=4)
    for step_y in [38, 58, 78, 96]:
        draw.line([lx + 4, step_y, lx + 28, step_y], fill="white", width=3)

    return ctk.CTkImage(light_image=img, dark_image=img, size=(width, height))


def create_tool_image(tool_name, size=(120, 90)):
    """Ilustrasi visual tiap perkakas sesuai desain prototype PDF."""
    w, h = size
    img = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    name = tool_name.lower()

    if "bor" in name:
        draw.rounded_rectangle([32, 20, 86, 42], radius=6, fill=YELLOW_TOOL, outline=DARK_GREY, width=2)
        draw.rectangle([18, 26, 32, 36], fill=DARK_GREY)
        draw.line([6, 31, 18, 31], fill="#64748B", width=3)
        draw.polygon([(48, 42), (62, 42), (56, 70), (43, 70)], fill=YELLOW_TOOL, outline=DARK_GREY)
        draw.rounded_rectangle([36, 68, 68, 80], radius=4, fill=DARK_GREY)
    elif "tangga" in name:
        draw.line([54, 10, 30, 82], fill="#64748B", width=4)
        draw.line([62, 10, 86, 82], fill="#94A3B8", width=4)
        draw.line([58, 10, 68, 82], fill="#CBD5E1", width=3)
        for y in [26, 42, 58, 72]:
            draw.line([36, y, 80, y], fill="#475569", width=3)
    elif "pressure" in name or "washer" in name:
        draw.rounded_rectangle([38, 22, 82, 72], radius=10, fill=YELLOW_TOOL, outline=DARK_GREY, width=2)
        draw.rectangle([45, 12, 75, 22], fill=DARK_GREY)
        draw.ellipse([32, 62, 48, 78], fill=DARK_GREY)
        draw.ellipse([72, 62, 88, 78], fill=DARK_GREY)
    elif "toolbox" in name:
        draw.rounded_rectangle([24, 32, 96, 76], radius=6, fill="#DC2626", outline=DARK_GREY, width=2)
        draw.rectangle([24, 46, 96, 51], fill=DARK_GREY)
        draw.rounded_rectangle([46, 20, 74, 32], radius=4, outline=DARK_GREY, width=3)
    elif "saw" in name:
        draw.pieslice([30, 26, 86, 82], start=180, end=360, fill="#94A3B8", outline=DARK_GREY, width=2)
        draw.ellipse([42, 40, 74, 72], fill="#E2E8F0", outline="#475569", width=2)
        draw.rounded_rectangle([40, 18, 82, 36], radius=5, fill=YELLOW_TOOL, outline=DARK_GREY, width=2)
    else:
        draw.rounded_rectangle([25, 22, 95, 74], radius=8, fill=NAVY, outline=DARK_GREY, width=2)
        draw.rectangle([34, 32, 68, 64], fill=ORANGE)
        draw.ellipse([74, 36, 88, 50], fill="white")

    return ctk.CTkImage(light_image=img, dark_image=img, size=size)


_active_scroll_canvas = None
_drag_state = {"y": 0, "dragging": False}

def _find_scrollable_canvas_under_cursor(widget):
    """Mencari CTkScrollableFrame yang sedang berada tepat di bawah kursor."""
    curr = widget
    while curr is not None:
        if hasattr(curr, "_parent_canvas"):
            return curr._parent_canvas
        curr = getattr(curr, "master", None)
    return _active_scroll_canvas

def _global_mousewheel_handler(event):
    canvas = _find_scrollable_canvas_under_cursor(event.widget)
    if canvas is not None:
        try:
            if canvas.winfo_exists():
                # Mendukung touchpad 2 jari (delta halus) maupun roda mouse (delta 120)
                if abs(event.delta) >= 120:
                    step = int(-1 * (event.delta / 60))
                else:
                    step = -2 if event.delta > 0 else 2
                canvas.yview_scroll(step, "units")
        except Exception:
            pass

def _on_touch_press(event):
    # Abaikan jika menekan tombol input teks agar bisa seleksi teks
    if isinstance(event.widget, (str,)) or event.widget.__class__.__name__ in ("Entry", "Text"):
        return
    canvas = _find_scrollable_canvas_under_cursor(event.widget)
    if canvas is not None:
        _drag_state["y"] = event.y_root
        _drag_state["dragging"] = True
        _drag_state["canvas"] = canvas

def _on_touch_drag(event):
    if not _drag_state.get("dragging"):
        return
    canvas = _drag_state.get("canvas")
    if canvas is not None:
        try:
            if canvas.winfo_exists():
                dy = _drag_state["y"] - event.y_root
                if abs(dy) >= 4:
                    step = int(dy / 4)
                    canvas.yview_scroll(step, "units")
                    _drag_state["y"] = event.y_root
        except Exception:
            pass

def _on_touch_release(event):
    _drag_state["dragging"] = False

def bind_mousewheel_to_scrollframe(scroll_frame):
    """Mengaktifkan scroll 2 jari touchpad laptop + drag 1 jari layar sentuh/mouse."""
    global _active_scroll_canvas
    canvas = scroll_frame._parent_canvas
    _active_scroll_canvas = canvas

    root = scroll_frame.winfo_toplevel()
    root.bind_all("<MouseWheel>", _global_mousewheel_handler)
    # Dukungan Linux / touchpad tertentu
    root.bind_all("<Button-4>", lambda e: _global_mousewheel_handler(type("E", (), {"delta": 120, "widget": e.widget})()))
    root.bind_all("<Button-5>", lambda e: _global_mousewheel_handler(type("E", (), {"delta": -120, "widget": e.widget})()))
    # Dukungan drag 1 jari (layar sentuh HP/tablet atau klik-geser seperti layar HP)
    root.bind_all("<ButtonPress-1>", _on_touch_press, add="+")
    root.bind_all("<B1-Motion>", _on_touch_drag, add="+")
    root.bind_all("<ButtonRelease-1>", _on_touch_release, add="+")