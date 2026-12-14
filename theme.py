"""The dark look of the window, with rounded controls in the style of shadcn/ui.

Tk draws square controls, so each rounded part is a small SVG picture. Tk stretches the
middle of a picture and leaves the corners alone, which keeps them round at any width.
"""

import ctypes
import tkinter as tk
from ctypes import byref, c_int, wintypes
from tkinter import ttk

BACKGROUND = "#09090b"
SURFACE = "#18181b"
HOVER = "#27272a"
BORDER = "#3f3f46"
TEXT = "#fafafa"
MUTED = "#a1a1aa"
ACCENT = "#3b82f6"

# Windows number for "draw the title bar dark"
DWMWA_USE_IMMERSIVE_DARK_MODE = 20

# Tk forgets a picture that nothing in Python holds on to
pictures = []


def apply_dark_theme(window):
    window.configure(background=BACKGROUND)
    style = ttk.Style(window)
    # "clam" is the built-in theme that accepts new colours on every part
    style.theme_use("clam")
    style.configure(".", background=BACKGROUND, foreground=TEXT, font=("Segoe UI", 10))
    style.configure("Muted.TLabel", foreground=MUTED)

    style_button(window, style)
    style_checkbox(window, style)
    style_dropdown(window, style)
    style_slider(window, style)

    # "clam" paints a light background on hover, which would show behind the round corners
    for name in ("TButton", "TCheckbutton", "Horizontal.TScale"):
        style.map(name, background=[("pressed", BACKGROUND), ("active", BACKGROUND)])


def draw(window, width, height, shapes):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">{shapes}</svg>'
    picture = tk.PhotoImage(master=window, data=svg, format="svg")
    pictures.append(picture)
    return picture


def rounded_box(window, fill, border, radius=6):
    """A 20 x 20 box with round corners, to be stretched to any size."""
    shape = f'<rect x="0.5" y="0.5" width="19" height="19" rx="{radius}" fill="{fill}" stroke="{border}"/>'
    return draw(window, 20, 20, shape)


def style_button(window, style):
    style.element_create(
        "Rounded.button",
        "image",
        rounded_box(window, BACKGROUND, BORDER),
        ("pressed", rounded_box(window, HOVER, BORDER)),
        ("active", rounded_box(window, HOVER, BORDER)),
        ("focus", rounded_box(window, BACKGROUND, ACCENT)),
        border=8,
        sticky="nswe",
    )
    style.layout("TButton", [
        ("Rounded.button", {"sticky": "nswe", "children": [
            ("Button.label", {"sticky": "nswe"}),
        ]}),
    ])
    style.configure("TButton", anchor="center")


def style_checkbox(window, style):
    # The pictures are wider than the box to leave a gap before the text
    empty = f'<rect x="0.5" y="0.5" width="17" height="17" rx="4" fill="{BACKGROUND}" stroke="{BORDER}"/>'
    focused = f'<rect x="0.5" y="0.5" width="17" height="17" rx="4" fill="{BACKGROUND}" stroke="{ACCENT}"/>'
    ticked = (
        f'<rect width="18" height="18" rx="4" fill="{ACCENT}"/>'
        '<path d="M4.5 9.5 L7.5 12.5 L13.5 6" fill="none" stroke="#ffffff" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )
    style.element_create(
        "Rounded.check",
        "image",
        draw(window, 26, 18, empty),
        ("selected", draw(window, 26, 18, ticked)),
        ("focus", draw(window, 26, 18, focused)),
        sticky="w",
    )
    style.layout("TCheckbutton", [
        ("Checkbutton.padding", {"sticky": "nswe", "children": [
            ("Rounded.check", {"side": "left", "sticky": ""}),
            ("Checkbutton.label", {"side": "left", "sticky": ""}),
        ]}),
    ])
    style.configure("TCheckbutton", padding=(0, 3))


def style_dropdown(window, style):
    """The closed field (Select.TButton), its list (Popover.TFrame) and each row (Item.TButton)."""
    chevron = (
        f'<path d="M5 8 L10 13 L15 8" fill="none" stroke="{MUTED}" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )
    style.element_create("Select.chevron", "image", draw(window, 20, 20, chevron))
    style.layout("Select.TButton", [
        ("Rounded.button", {"sticky": "nswe", "children": [
            ("Select.chevron", {"side": "right", "sticky": ""}),
            ("Button.label", {"side": "left", "sticky": "w"}),
        ]}),
    ])
    style.configure("Select.TButton", padding=0, anchor="w")

    style.element_create(
        "Rounded.popover", "image", rounded_box(window, SURFACE, BORDER), border=8, sticky="nswe"
    )
    style.layout("Popover.TFrame", [("Rounded.popover", {"sticky": "nswe"})])

    style.element_create(
        "Rounded.item",
        "image",
        rounded_box(window, SURFACE, SURFACE, radius=4),
        ("active", rounded_box(window, HOVER, HOVER, radius=4)),
        ("focus", rounded_box(window, HOVER, HOVER, radius=4)),
        border=6,
        sticky="nswe",
    )
    tick = (
        f'<path d="M3 8 L6 11 L12 4.5" fill="none" stroke="{TEXT}" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )
    style.element_create(
        "Item.tick", "image", draw(window, 16, 16, ""), ("selected", draw(window, 16, 16, tick))
    )
    style.layout("Item.TButton", [
        ("Rounded.item", {"sticky": "nswe", "children": [
            ("Item.tick", {"side": "right", "sticky": ""}),
            ("Button.label", {"side": "left", "sticky": "w"}),
        ]}),
    ])
    # The rows sit on the list, so the pixels around their round corners take its colour
    style.configure("Item.TButton", anchor="w", background=SURFACE)
    style.map("Item.TButton", background=[("pressed", SURFACE), ("active", SURFACE)])


def style_slider(window, style):
    # A 6 px line in the middle of an 18 px tall picture, so the round handle has room
    line = f'<rect y="6" width="20" height="6" rx="3" fill="{HOVER}"/>'
    handle = f'<circle cx="9" cy="9" r="8" fill="{TEXT}" stroke="{ACCENT}" stroke-width="2"/>'
    style.element_create(
        "Rounded.trough", "image", draw(window, 20, 18, line), border=(8, 0), padding=0, sticky="we"
    )
    style.element_create("Round.slider", "image", draw(window, 18, 18, handle))
    style.layout("Horizontal.TScale", [
        ("Rounded.trough", {"sticky": "we", "children": [
            ("Round.slider", {"side": "left", "sticky": ""}),
        ]}),
    ])


def darken_title_bar(window):
    window.update_idletasks()
    handle = wintypes.HWND(ctypes.windll.user32.GetParent(window.winfo_id()))
    ctypes.windll.dwmapi.DwmSetWindowAttribute(
        handle, DWMWA_USE_IMMERSIVE_DARK_MODE, byref(c_int(1)), ctypes.sizeof(c_int)
    )
