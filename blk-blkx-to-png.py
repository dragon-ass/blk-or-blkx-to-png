from PIL import Image, ImageDraw
import re, os, sys, traceback

def popup(title, message):
    """Show a simple message box."""
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo(title, message)
        root.destroy()
    except Exception:
        print(f"{title}: {message}")

def ask_for_file():
    """Ask user to pick a .blk or .blkx file."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        path = filedialog.askopenfilename(
            title="Select a .blk or .blkx file",
            filetypes=[("War Thunder crosshair", "*.blk *.blkx"), ("All files", "*.*")]
        )
        root.destroy()
        return path if path else None
    except Exception:
        return None

try:
    # --- Get input file ---
    if len(sys.argv) > 1:
        INPUT_FILE = sys.argv[1]
    else:
        INPUT_FILE = ask_for_file()

    if not INPUT_FILE or not os.path.isfile(INPUT_FILE):
        popup("No File Selected", "Please choose a valid .blk or .blkx file.")
        sys.exit()

    # --- Settings ---
    IMG_SIZE = 1024
    LINE_WIDTH = 2
    MARGIN = 0.05
    LINE_COLOR = (0, 0, 0, 255)
    BACKGROUND = (0, 0, 0, 0)

    base_name = os.path.splitext(INPUT_FILE)[0]
    OUTPUT_FILE = f"{base_name}_render.png"

    # --- Load file ---
    with open(INPUT_FILE, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    # --- Parse geometry ---
    line_pattern = re.compile(r"line:p4=([0-9eE+\-\.]+),\s*([0-9eE+\-\.]+),\s*([0-9eE+\-\.]+),\s*([0-9eE+\-\.]+)")
    lines = [tuple(map(float, m)) for m in line_pattern.findall(text)]

    quad_pattern = re.compile(
        r"tl:p2\s*=\s*([0-9eE+\-\.]+),\s*([0-9eE+\-\.]+);"
        r"tr:p2\s*=\s*([0-9eE+\-\.]+),\s*([0-9eE+\-\.]+);"
        r"br:p2\s*=\s*([0-9eE+\-\.]+),\s*([0-9eE+\-\.]+);"
        r"bl:p2\s*=\s*([0-9eE+\-\.]+),\s*([0-9eE+\-\.]+);"
    )
    quads = [tuple(map(float, m)) for m in quad_pattern.findall(text)]

    if not lines and not quads:
        popup("Nothing to Draw", "The file does not contain drawable shapes.")
        sys.exit()

    # --- Normalize coordinates ---
    all_x = [x for c in lines for x in (c[0], c[2])] + [x for q in quads for x in q[::2]]
    all_y = [y for c in lines for y in (c[1], c[3])] + [y for q in quads for y in q[1::2]]

    x_min, x_max = min(all_x), max(all_x)
    y_min, y_max = min(all_y), max(all_y)

    scale_x = (1 - 2 * MARGIN) * IMG_SIZE / (x_max - x_min)
    scale_y = (1 - 2 * MARGIN) * IMG_SIZE / (y_max - y_min)
    scale = min(scale_x, scale_y)

    def to_img_coords(x, y):
        x_img = (x - x_min) * scale + IMG_SIZE * MARGIN
        y_img = IMG_SIZE - ((y - y_min) * scale + IMG_SIZE * MARGIN)
        return (x_img, y_img)

    # --- Draw ---
    img = Image.new("RGBA", (IMG_SIZE, IMG_SIZE), BACKGROUND)
    draw = ImageDraw.Draw(img)

    for (x1, y1, x2, y2) in lines:
        draw.line([to_img_coords(x1, y1), to_img_coords(x2, y2)], fill=LINE_COLOR, width=LINE_WIDTH)

    for q in quads:
        pts = [to_img_coords(q[i], q[i + 1]) for i in range(0, len(q), 2)]
        draw.polygon(pts, outline=LINE_COLOR)

    # --- Save ---
    img.save(OUTPUT_FILE)
    popup("Render Complete", f"Saved as:\n{OUTPUT_FILE}")

except Exception as e:
    popup("Error", f"Something went wrong:\n\n{traceback.format_exc()}")
