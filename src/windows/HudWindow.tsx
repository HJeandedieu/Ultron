import { useEffect } from "react";
import { getCurrentWindow } from "@tauri-apps/api/window";

function HudWindow() {
  useEffect(() => {
    const handleKeyDown = async (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;

      try {
        await getCurrentWindow().hide();
      } catch (error) {
        console.error("Could not hide HUD:", error);
      }
    };

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  return (
    <section>
      <h1>Ultron HUD</h1>
    </section> 
  );
}

export { HudWindow };