import { Moon, Sun } from "lucide-react";
import { useAppTheme } from "@/components/theme/ThemeProvider";

const options = [
  {
    value: "light",
    label: "Light",
    description: "Bright surfaces and dark text.",
    icon: Sun,
  },
  {
    value: "dark",
    label: "Dark",
    description: "Dark surfaces and light text.",
    icon: Moon,
  },
] as const;

export default function AppearanceSettings() {
  const { theme, saving, error, setTheme } = useAppTheme();

  return (
    <section className="panel space-y-4" aria-labelledby="appearance-heading">
      <div className="space-y-1">
        <h2 id="appearance-heading">Appearance</h2>
        <p id="appearance-description" className="text-caption">
          Choose a theme for the dashboard and HUD. Your preference is saved on
          this device.
        </p>
      </div>

      <fieldset
        disabled={saving}
        aria-describedby="appearance-description"
        className="grid grid-cols-1 gap-3 sm:grid-cols-2"
      >
        <legend className="sr-only">Color theme</legend>

        {options.map(({ value, label, description, icon: Icon }) => (
          <label
            key={value}
            className={[
              "flex cursor-pointer items-start gap-3 rounded-lg border p-4",
              "transition-colors hover:bg-muted/50",
              theme === value ? "border-primary bg-muted" : "border-border",
              saving ? "cursor-wait opacity-60" : "",
            ].join(" ")}
          >
            <input
              type="radio"
              name="theme"
              value={value}
              checked={theme === value}
              onChange={() => {
                void setTheme(value);
              }}
              className="mt-1 size-4 shrink-0 accent-primary"
            />

            <Icon aria-hidden="true" className="mt-0.5 size-5 shrink-0" />

            <span className="min-w-0">
              <span className="block font-medium">{label}</span>
              <span className="text-caption mt-1 block">{description}</span>
            </span>
          </label>
        ))}
      </fieldset>

      {saving && (
        <p role="status" className="text-caption">
          Saving appearance…
        </p>
      )}

      {error && (
        <p role="alert" className="status-notice">
          {error}
        </p>
      )}
    </section>
  );
}
