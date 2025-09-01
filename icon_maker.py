from PIL import Image, ImageDraw

def convert_to_rounded_ico(input_image_path, output_icon_path="logo.ico", size=(1024, 1024), radius=8, bg_color=(255, 255, 255, 255)):
    try:
        img = Image.open(input_image_path).convert("RGBA")
        img = img.resize(size, Image.LANCZOS)

        # Background layer (solid color)
        background = Image.new("RGBA", size, bg_color)

        # Create rounded mask
        mask = Image.new("L", size, 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle((0, 0, size[0], size[1]), radius=radius, fill=255)

        # Paste original image onto background using mask
        background.paste(img, (0, 0), mask=mask)

        background.save(output_icon_path, format="ICO")
        print(f"✅ Rounded .ico saved with background: {output_icon_path}")
    except Exception as e:
        print(f"❌ Error: {e}")

# Example usage
convert_to_rounded_ico("TIRD1.png", bg_color=(255, 255, 255, 255))  # White background
