import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { emit, listen } from "@tauri-apps/api/event";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { invoke } from "@tauri-apps/api/core";
import { createWindowIcon } from "@/lib/windowIcon";


type Theme = "light" | "dark";

type ThemeContextValue = {
  theme: Theme;
  saving: boolean;
  error: string | null;
  setTheme: (theme: Theme) => Promise<void>;
};

const STORAGE_KEY = "ultron-theme";
const THEME_EVENT = "ultron:theme-changed";

const ThemeContext = createContext<ThemeContextValue | null>(null);

function isTheme(value: unknown): value is Theme {
  return value === "light" || value === "dark";
}

function readTheme(): Theme {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    return isTheme(saved) ? saved : "light";
  } catch {
    return "light";
  }
}

function applyTheme(theme: Theme) {
  document.documentElement.classList.toggle("dark", theme === "dark");
  document.documentElement.style.colorScheme = theme;
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, updateTheme] = useState<Theme>(readTheme);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let disposed = false;
    setSaving(true);
    void invoke<Theme | null>("read_theme")
      .then(async (saved) => {
        if (disposed) return;
        const restored = isTheme(saved) ? saved : readTheme();
        if (saved === null) await invoke("save_theme", { theme: restored });
        if (disposed) return;
        localStorage.setItem(STORAGE_KEY, restored);
        applyTheme(restored);
        updateTheme(restored);
      })
      .catch(() => { if (!disposed) setError("Your saved theme could not be loaded."); })
      .finally(() => { if (!disposed) setSaving(false); });
    return () => { disposed = true; };
  }, []);

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  useEffect(() => {
    let disposed = false;
    let unlisten: (() => void) | undefined;

    function receiveTheme(value: unknown) {
      if (!disposed && isTheme(value)) {
        applyTheme(value);
        updateTheme(value);
      }
    }

    function handleStorage(event: StorageEvent) {
      if (event.key === STORAGE_KEY) {
        receiveTheme(event.newValue ?? "light");
      }
    }

    window.addEventListener("storage", handleStorage);

    void listen<Theme>(THEME_EVENT, (event) => {
      receiveTheme(event.payload);
    })
      .then((stopListening) => {
        if (disposed) {
          stopListening();
          return;
        }

        unlisten = stopListening;

        // Recheck after registering, in case another window changed it.
        receiveTheme(readTheme());
      })
      .catch(() => {
        if (!disposed) {
          setError("Theme synchronization could not be initialized.");
        }
      });

    return () => {
      disposed = true;
      unlisten?.();
      window.removeEventListener("storage", handleStorage);
    };
  }, []);

  async function setTheme(nextTheme: Theme) {
    if (saving) return;

    setSaving(true);
    setError(null);

    try {
      await invoke("save_theme", { theme: nextTheme });
      localStorage.setItem(STORAGE_KEY, nextTheme);
    } catch {
      setError("Your theme preference could not be saved.");
      setSaving(false);
      return;
    }

    applyTheme(nextTheme);
    updateTheme(nextTheme);

    try {
      await emit(THEME_EVENT, nextTheme);
    } catch {
      setError("Theme saved, but another window may need reopening to update.");
    } finally {
      setSaving(false);
    }
  }

  useEffect(() => {
  let cancelled = false;
  const currentWindow = getCurrentWindow();

  async function updateWindowAppearance() {
    // Make the native title bar match the app's selected theme.
    await currentWindow.setTheme(theme);

    const icon = await createWindowIcon(theme);

    try {
      if (!cancelled) {
        await currentWindow.setIcon(icon);
      }
    } finally {
      await icon.close();
    }
  }

  void updateWindowAppearance().catch((error) => {
    console.error("Could not update native window appearance:", error);
  });

  return () => {
    cancelled = true;
  };
}, [theme]);


  return (
    <ThemeContext.Provider value={{ theme, saving, error, setTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useAppTheme() {
  const context = useContext(ThemeContext);

  if (!context) {
    throw new Error("useAppTheme must be used inside ThemeProvider.");
  }

  return context;
}
