import { useEffect, useState } from "react";
import { DashboardWindow } from "./windows/DashboardWindow";
import { HudWindow } from "./windows/HudWindow";
import { getCurrentWindow } from "@tauri-apps/api/window";
import "./App.css";

function App() {
  const [windowLabel, setWindowLabel] = useState<string | null>(null);

  useEffect(() => {
    const currentWindow = getCurrentWindow();
    setWindowLabel(currentWindow.label);
  }, []);

  if (!windowLabel) return null;

  switch (windowLabel) {
    case "dashboard":
      return <DashboardWindow />;

    case "hud":
      return <HudWindow />;
  }
}

export default App;
