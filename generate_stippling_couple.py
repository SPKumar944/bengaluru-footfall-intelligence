import cv2
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image

def generate_high_fidelity_stippling(
    image_path="couple_cropped_white.png",
    target_dots=420000,
    gamma=1.25,
    seed=42
):
    """
    High-Fidelity Blue-Noise Stippling for 61x91 cm poster with 49x69 cm mount.
    Generates two 300 DPI PDFs:
      1) final_artwork_black_pen_simulation.pdf (Rich ink black pen finish)
      2) stippling_guide_for_inking.pdf (Muted gray guide for manual dotting)
    """
    print(f"Loading {image_path}...")
    img = cv2.imread(image_path)
    h_orig, w_orig = img.shape[:2]
    
    # 4x Smooth Lanczos upsampling for high-resolution density field
    scale_factor = 4
    img_hd = cv2.resize(img, (w_orig * scale_factor, h_orig * scale_factor), interpolation=cv2.INTER_LANCZOS4)
    gray = cv2.cvtColor(img_hd, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape

    # Isolate subject: pure white background pixels (>250) have 0 density
    mask = gray < 250

    # 1. CLAHE + Edge preservation to capture eyes, jewelry, silk saree sheen & facial shadows
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(16, 16))
    enhanced_gray = clahe.apply(gray)
    blended = cv2.addWeighted(gray, 0.4, enhanced_gray, 0.6, 0)
    
    gaussian = cv2.GaussianBlur(blended, (0, 0), sigmaX=1.5)
    unsharp = cv2.addWeighted(blended, 1.35, gaussian, -0.35, 0)
    unsharp[~mask] = 255

    # 2. Continuous Tone-Mapped Density Field
    density = (255.0 - unsharp.astype(np.float32)) / 255.0
    density[~mask] = 0.0
    
    # Gamma adjustment preserves midtone richness (dhoti drapery, skin gradient)
    density = np.power(density, gamma)
    density = density * (target_dots / np.sum(density))
    density = np.clip(density, 0.0, 1.0)

    # 3. Serpentine Blue-Noise Dithering with Jittered Threshold
    # Prevents random Poisson clumping and eliminates directional worm artifacts
    np.random.seed(seed)
    jitter_map = np.random.uniform(-0.16, 0.16, (h, w)).astype(np.float32)

    print("Running serpentine error-diffusion stippling...")
    buffer = density.copy()
    dots = []
    
    for y in range(h):
        if y % 2 == 0:
            for x in range(w):
                val = buffer[y, x]
                thresh = 0.5 + jitter_map[y, x]
                if val >= thresh:
                    dots.append((x, y))
                    err = val - 1.0
                else:
                    err = val - 0.0
                if x + 1 < w: buffer[y, x + 1] += err * (7.0 / 16.0)
                if y + 1 < h:
                    if x > 0: buffer[y + 1, x - 1] += err * (3.0 / 16.0)
                    buffer[y + 1, x] += err * (5.0 / 16.0)
                    if x + 1 < w: buffer[y + 1, x + 1] += err * (1.0 / 16.0)
        else:
            for x in range(w - 1, -1, -1):
                val = buffer[y, x]
                thresh = 0.5 + jitter_map[y, x]
                if val >= thresh:
                    dots.append((x, y))
                    err = val - 1.0
                else:
                    err = val - 0.0
                if x > 0: buffer[y, x - 1] += err * (7.0 / 16.0)
                if y + 1 < h:
                    if x + 1 < w: buffer[y + 1, x + 1] += err * (3.0 / 16.0)
                    buffer[y + 1, x] += err * (5.0 / 16.0)
                    if x > 0: buffer[y + 1, x - 1] += err * (1.0 / 16.0)

    dots = np.array(dots, dtype=np.float32)
    print(f"Generated {len(dots):,} organic stipple dots.")

    # 4. Continuous Sub-Pixel Jitter
    np.random.seed(seed + 10)
    dots[:, 0] += np.random.uniform(-0.4, 0.4, len(dots))
    dots[:, 1] += np.random.uniform(-0.4, 0.4, len(dots))

    x_coords = dots[:, 0]
    y_coords = h - dots[:, 1]

    # Map to 61 x 91 cm canvas
    scale_w = 45.0 / w
    scale_h = 65.0 / h
    scale = min(scale_w, scale_h)

    scaled_w = w * scale
    scaled_h = h * scale

    img_offset_x = (61.0 - scaled_w) / 2.0
    img_offset_y = (91.0 - scaled_h) / 2.0

    new_x = img_offset_x + x_coords * scale
    new_y = img_offset_y + y_coords * scale

    def save_poster(pdf_name, png_name, dot_color, dot_size, border_color):
        fig, ax = plt.subplots(figsize=(61 / 2.54, 91 / 2.54))
        
        ax.scatter(new_x, new_y, s=dot_size, color=dot_color, marker="o", linewidths=0)
        
        # 49 x 69 cm mount rect
        mount_rect = patches.Rectangle(
            ((61.0 - 49.0) / 2.0, (91.0 - 69.0) / 2.0),
            49.0,
            69.0,
            linewidth=3.5,
            edgecolor=border_color,
            facecolor="none"
        )
        ax.add_patch(mount_rect)
        
        # 61 x 91 cm outer dashed border
        outer_rect = patches.Rectangle(
            (0, 0),
            61.0,
            91.0,
            linewidth=1,
            edgecolor="#999999",
            facecolor="none",
            linestyle="--"
        )
        ax.add_patch(outer_rect)
        
        ax.set_xlim(-1, 62)
        ax.set_ylim(-1, 92)
        ax.set_aspect("equal")
        ax.axis("off")
        
        plt.savefig(pdf_name, format="pdf", dpi=300, bbox_inches="tight", pad_inches=0)
        print(f"Saved: {pdf_name}")
        if png_name:
            plt.savefig(png_name, format="png", dpi=200, bbox_inches="tight", pad_inches=0)
            print(f"Saved: {png_name}")
        plt.close()

    # 1. Final Black Pen Artwork Simulation
    save_poster(
        "final_artwork_black_pen_simulation.pdf",
        "final_artwork_black_pen_simulation.png",
        dot_color="#111111",
        dot_size=0.6,
        border_color="#1a1a1a"
    )

    # 2. Artist Stippling Guide for Inking
    save_poster(
        "stippling_guide_for_inking.pdf",
        "stippling_guide_for_inking.png",
        dot_color="#888888",
        dot_size=0.5,
        border_color="#444444"
    )
    print("All print-ready deliverables created successfully!")

if __name__ == "__main__":
    generate_high_fidelity_stippling()
