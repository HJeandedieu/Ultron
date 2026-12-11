import { useEffect, useRef, useState } from "react";
import { getTracking, updateTracking } from "@/lib/api";
import { Switch } from "@/components/ui/switch";
import { Button } from "@/components/ui/button";

export function TrackingToggle() {
  const [enabled, setEnabled] = useState<boolean | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const saveInProgress = useRef(false);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      setLoading(true);
      setError(null);

      try {
        const result = await getTracking();

        if (!cancelled) {
          setEnabled(result.enabled);
        }
      } catch (error: unknown) {
        if (!cancelled) {
          setEnabled(null);
          setError(
            error instanceof Error
              ? error.message
              : "Could not load tracking permission.",
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    void load();

    return () => {
      cancelled = true;
    };
  }, [attempt]);

  async function handleChange(nextEnabled: boolean) {
    if (saveInProgress.current || loading || enabled === null) return;

    saveInProgress.current = true;
    setSaving(true);
    setError(null);

    try {
      const result = await updateTracking({ enabled: nextEnabled });
      setEnabled(result.enabled);
    } catch (error: unknown) {
      // A timeout may happen after the backend saved the preference.
      // Require a fresh read instead of displaying an uncertain state.
      setEnabled(null);
      setError(
        error instanceof Error
          ? error.message
          : "Could not save tracking permission.",
      );
    } finally {
      saveInProgress.current = false;
      setSaving(false);
    }
  }

  const status = loading
    ? "Loading…"
    : saving
      ? "Saving…"
      : enabled === null
        ? "Unknown — refresh required"
        : enabled
          ? "On"
          : "Off";

  return (
    <section
      aria-labelledby="tracking-heading"
      className="panel space-y-4 rounded-xl border p-4"
    >
      <h2 id="tracking-heading" className="font-semibold">
        Activity tracking
      </h2>

      <div className="flex flex-wrap items-center gap-3">
        <Switch
          aria-label="Activity tracking"
          checked={enabled === true}
          disabled={loading || saving || enabled === null}
          onCheckedChange={(checked) => void handleChange(checked)}
        />

        <span role="status" aria-live="polite">
          {status}
        </span>

        <Button
          type="button"
          variant="outline"
          disabled={loading || saving}
          onClick={() => setAttempt((previous) => previous + 1)}
        >
          Refresh
        </Button>
      </div>

      <p className="text-sm text-muted-foreground">
        When enabled, Ultron records app launches and foreground usage to
        suggest startup apps.
      </p>

      {error && (
        <p role="alert" className="status-notice">
          {error}
        </p>
      )}
    </section>
  );
}
