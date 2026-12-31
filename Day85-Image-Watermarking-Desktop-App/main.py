import os
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk
from PIL import Image, ImageDraw, ImageFont, ImageTk

POSITIONS = [
    "Bottom Right",
    "Bottom Left",
    "Top Right",
    "Top Left",
    "Center",
]


class WatermarkApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Watermark Studio — Tkinter + Pillow")
        self.root.geometry("1020x680")
        self.root.minsize(820, 560)

        self.source_image: Image.Image | None = None
        self.logo_image: Image.Image | None = None
        self.preview_image: Image.Image | None = None
        self.preview_photo: ImageTk.PhotoImage | None = None

        self.mode_var = tk.StringVar(value="text")
        self.text_var = tk.StringVar(value="@yourhandle.com")
        self.position_var = tk.StringVar(value="Bottom Right")
        self.opacity_var = tk.IntVar(value=65)
        self.scale_var = tk.IntVar(value=22)
        self.margin_var = tk.IntVar(value=24)
        self.text_color = (255, 255, 255)
        self.color_hex_var = tk.StringVar(value="#FFFFFF")

        self._build_ui()
        self._bind_events()
        self._toggle_mode()

    def _build_ui(self) -> None:
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill=tk.BOTH, expand=True)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        # Left control panel
        controls = ttk.Labelframe(main, text="Watermark Controls", padding=12)
        controls.grid(row=0, column=0, sticky="ns", padx=(0, 12))

        ttk.Button(controls, text="Open Image...", command=self.open_image).pack(fill=tk.X, pady=(0, 8))

        mode_frame = ttk.Frame(controls)
        mode_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Radiobutton(
            mode_frame, text="Text", value="text", variable=self.mode_var, command=self._toggle_mode
        ).pack(side=tk.LEFT, expand=True)
        ttk.Radiobutton(
            mode_frame, text="Logo PNG", value="logo", variable=self.mode_var, command=self._toggle_mode
        ).pack(side=tk.LEFT, expand=True)

        # Dedicated container so toggling never references an unpacked sibling
        self.mode_container = ttk.Frame(controls)
        self.mode_container.pack(fill=tk.X, pady=(0, 10))

        # Text controls
        self.text_group = ttk.Labelframe(self.mode_container, text="Text Settings", padding=8)
        ttk.Label(self.text_group, text="Watermark text:").pack(anchor="w")
        ttk.Entry(self.text_group, textvariable=self.text_var).pack(fill=tk.X, pady=(2, 8))

        color_row = ttk.Frame(self.text_group)
        color_row.pack(fill=tk.X)
        ttk.Button(color_row, text="Pick Color", command=self.pick_color).pack(side=tk.LEFT)
        ttk.Label(color_row, textvariable=self.color_hex_var).pack(side=tk.LEFT, padx=(8, 0))

        # Logo controls
        self.logo_group = ttk.Labelframe(self.mode_container, text="Logo Settings", padding=8)
        ttk.Button(self.logo_group, text="Choose Logo...", command=self.open_logo).pack(fill=tk.X)
        self.logo_label = ttk.Label(self.logo_group, text="No logo selected", wraplength=210)
        self.logo_label.pack(anchor="w", pady=(4, 0))

        # Shared placement controls
        ttk.Label(controls, text="Position:").pack(anchor="w")
        ttk.Combobox(
            controls, values=POSITIONS, textvariable=self.position_var, state="readonly"
        ).pack(fill=tk.X, pady=(2, 10))

        self._add_slider(controls, "Opacity (%)", self.opacity_var, 5, 100)
        self._add_slider(controls, "Size Scale (%)", self.scale_var, 5, 60)
        self._add_slider(controls, "Edge Margin (px)", self.margin_var, 0, 120)

        ttk.Separator(controls).pack(fill=tk.X, pady=12)

        ttk.Button(controls, text="Save Watermarked Image...", command=self.save_image).pack(fill=tk.X)
        self.status_var = tk.StringVar(value="Load an image to begin.")
        ttk.Label(controls, textvariable=self.status_var, wraplength=220, foreground="#555").pack(
            anchor="w", pady=(8, 0)
        )

        # Right preview canvas
        preview_frame = ttk.Labelframe(main, text="Live Preview", padding=8)
        preview_frame.grid(row=0, column=1, sticky="nsew")
        preview_frame.rowconfigure(0, weight=1)
        preview_frame.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(preview_frame, bg="#1e1e1e", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")

    def _add_slider(
        self, parent: ttk.Widget, label: str, var: tk.IntVar, low: int, high: int
    ) -> None:
        header = ttk.Frame(parent)
        header.pack(fill=tk.X)
        ttk.Label(header, text=label).pack(side=tk.LEFT)
        ttk.Label(header, textvariable=var).pack(side=tk.RIGHT)
        ttk.Scale(parent, from_=low, to=high, variable=var, orient=tk.HORIZONTAL).pack(
            fill=tk.X, pady=(0, 8)
        )

    def _bind_events(self) -> None:
        self.canvas.bind("<Configure>", lambda _e: self.render_preview())
        for var in (self.text_var, self.position_var, self.opacity_var, self.scale_var, self.margin_var):
            var.trace_add("write", lambda *_args: self.render_preview())

    def _toggle_mode(self) -> None:
        self.text_group.pack_forget()
        self.logo_group.pack_forget()

        if self.mode_var.get() == "text":
            self.text_group.pack(fill=tk.X)
        else:
            self.logo_group.pack(fill=tk.X)

        self.render_preview()

    def pick_color(self) -> None:
        rgb, hex_color = colorchooser.askcolor(color=self.color_hex_var.get(), title="Watermark Color")
        if rgb and hex_color:
            self.text_color = (int(rgb[0]), int(rgb[1]), int(rgb[2]))
            self.color_hex_var.set(hex_color.upper())
            self.render_preview()

    def open_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Source Image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            self.source_image = Image.open(path).convert("RGBA")
            self.status_var.set(
                f"Loaded: {os.path.basename(path)} ({self.source_image.width}x{self.source_image.height})"
            )
            self.render_preview()
        except Exception as exc:
            messagebox.showerror("Error", f"Could not open image:\n{exc}")

    def open_logo(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Logo Image",
            filetypes=[("PNG / Images", "*.png *.webp *.jpg *.jpeg"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            self.logo_image = Image.open(path).convert("RGBA")
            self.logo_label.config(text=os.path.basename(path))
            self.render_preview()
        except Exception as exc:
            messagebox.showerror("Error", f"Could not open logo:\n{exc}")

    def _compute_coords(
        self, base_w: int, base_h: int, wm_w: int, wm_h: int, margin: int
    ) -> tuple[int, int]:
        pos = self.position_var.get()
        if pos == "Bottom Right":
            return base_w - wm_w - margin, base_h - wm_h - margin
        if pos == "Bottom Left":
            return margin, base_h - wm_h - margin
        if pos == "Top Right":
            return base_w - wm_w - margin, margin
        if pos == "Top Left":
            return margin, margin
        return (base_w - wm_w) // 2, (base_h - wm_h) // 2

    def _load_font(self, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        candidates = [
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        for font_path in candidates:
            if os.path.exists(font_path):
                try:
                    return ImageFont.truetype(font_path, size=max(12, size))
                except OSError:
                    continue
        return ImageFont.load_default()

    def apply_watermark(self, image: Image.Image) -> Image.Image:
        base = image.convert("RGBA")
        overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
        alpha = int(255 * (self.opacity_var.get() / 100))
        margin = int(self.margin_var.get())
        scale_ratio = self.scale_var.get() / 100

        if self.mode_var.get() == "logo" and self.logo_image is not None:
            target_w = max(24, int(base.width * scale_ratio))
            aspect = self.logo_image.height / max(1, self.logo_image.width)
            target_h = max(24, int(target_w * aspect))
            logo = self.logo_image.resize((target_w, target_h), Image.Resampling.LANCZOS).copy()

            r, g, b, a = logo.split()
            a = a.point(lambda px: int(px * (alpha / 255)))
            logo = Image.merge("RGBA", (r, g, b, a))

            x, y = self._compute_coords(base.width, base.height, logo.width, logo.height, margin)
            overlay.alpha_composite(logo, (x, y))
        else:
            text = self.text_var.get().strip()
            if text:
                font_size = max(14, int(min(base.width, base.height) * scale_ratio * 0.35))
                font = self._load_font(font_size)
                draw = ImageDraw.Draw(overlay)
                bbox = draw.textbbox((0, 0), text, font=font)
                text_w = bbox[2] - bbox[0]
                text_h = bbox[3] - bbox[1]
                x, y = self._compute_coords(base.width, base.height, text_w, text_h, margin)

                shadow_alpha = int(alpha * 0.55)
                draw.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0, shadow_alpha))
                draw.text((x, y), text, font=font, fill=(*self.text_color, alpha))

        return Image.alpha_composite(base, overlay)

    def render_preview(self) -> None:
        self.canvas.delete("all")
        if self.source_image is None:
            return

        canvas_w = max(1, self.canvas.winfo_width())
        canvas_h = max(1, self.canvas.winfo_height())

        watermarked = self.apply_watermark(self.source_image)
        ratio = min(canvas_w / watermarked.width, canvas_h / watermarked.height, 1.0)
        disp_w = max(1, int(watermarked.width * ratio))
        disp_h = max(1, int(watermarked.height * ratio))

        self.preview_image = watermarked.resize((disp_w, disp_h), Image.Resampling.LANCZOS)
        self.preview_photo = ImageTk.PhotoImage(self.preview_image.convert("RGB"))

        self.canvas.create_image(canvas_w // 2, canvas_h // 2, image=self.preview_photo, anchor=tk.CENTER)

    def save_image(self) -> None:
        if self.source_image is None:
            messagebox.showwarning("No Image", "Please open an image first.")
            return

        path = filedialog.asksaveasfilename(
            title="Save Watermarked Image",
            defaultextension=".jpg",
            filetypes=[("JPEG", "*.jpg *.jpeg"), ("PNG", "*.png"), ("WebP", "*.webp")],
        )
        if not path:
            return

        try:
            result = self.apply_watermark(self.source_image)
            ext = os.path.splitext(path)[1].lower()
            if ext == ".png":
                result.save(path, format="PNG")
            elif ext == ".webp":
                result.save(path, format="WEBP", quality=95)
            else:
                result.convert("RGB").save(path, format="JPEG", quality=95)
            self.status_var.set(f"Saved: {os.path.basename(path)}")
            messagebox.showinfo("Saved", f"Watermarked image saved to:\n{path}")
        except Exception as exc:
            messagebox.showerror("Save Failed", f"Could not save image:\n{exc}")


def main() -> None:
    root = tk.Tk()
    WatermarkApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()