import AppearanceSettings from "@/components/layout/AppearanceSettings";
import { TrackingToggle } from "@/components/layout/TrackingToggle";
import { StartupPanel } from "@/components/layout/StartupPanel";

type SettingsPageProps = {
  startupCounter: number;
  onStartupChanged: () => void;
};

export default function SettingsPage({
  startupCounter,
  onStartupChanged,
}: SettingsPageProps) {
  return (
    <div className="flex flex-col gap-section">
      <header className="space-y-1">
        <h1>Settings</h1>
        <p className="text-sm text-muted-foreground">
          Manage appearance, activity tracking, and startup approvals.
        </p>
      </header>

      <AppearanceSettings />
      <TrackingToggle />

      <StartupPanel
        refreshCounter={startupCounter}
        onChanged={onStartupChanged}
      />
    </div>
  );
}
