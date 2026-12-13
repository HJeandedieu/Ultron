import { Image as TauriImage } from "@tauri-apps/api/image";
import logoUrl from "@/assets/logos/ultron-logo-transparent-black.png"

export async function createWindowIcon(theme: "light" | "dark") {
    const source = new window.Image();
    source.src = logoUrl;
    await source.decode();

    const canvas = document.createElement("canvas");
    canvas.width = source.naturalWidth;
    canvas.height = source.naturalHeight;

    const context = canvas.getContext("2d");
    if (!context) throw new Error("Could not prepare the window icon.");

    context.drawImage(source, 0, 0);

    const pixels = context.getImageData(
        0,
        0,
        canvas.width,
        canvas.height,
    );

    let left = canvas.width;
    let top = canvas.height;
    let right = -1;
    let bottom = -1;

    for (let y = 0; y < canvas.height; y++) {
        for(let x = 0; x < canvas.width; x++) {
            const alpha = pixels.data[(y * canvas.width + x) * 4 + 3];

            if (alpha > 32) {
                left = Math.min(left, x);
                top = Math.min(top, y);
                right = Math.max(right, x);
                bottom = Math.max(bottom, y);
            }
        }
    }

    if ( right < left ) throw new Error("The logo is empty.");

    const output = document.createElement("canvas");
    output.width = 64;
    output.height = 64;

    const result = output.getContext("2d");
    if (!result) throw new Error("Could not draw the window icon.");

    const width = right - left + 1;
    const height = bottom - top + 1;
    const scale = 60 / Math.max(width, height);

    result.drawImage(
        source,
        left,
        top,
        width,
        height,
        (64 - width * scale) / 2,
        (64 - height * scale) / 2,
        width * scale,
        height * scale,
    );

    result.globalCompositeOperation = "source-in";
    result.fillStyle = theme === "dark" ? "#ffffff" : "#000000";
    result.fillRect(0, 0, 64, 64);

    const rgba = result.getImageData(0, 0, 64, 64).data;

    return TauriImage.new(new Uint8Array(rgba), 64, 64);
}