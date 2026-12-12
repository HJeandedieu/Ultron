import ultronLogo from "@/assets/logos/ultron-logo-transparent-black.png";

type StartupScreenProps = {
  error?: string;
  onRetry?: () => void;
};

export default function StartupScreen({ error, onRetry }: StartupScreenProps) {
  return (
    <main className="startup-screen flex min-h-dvh items-center justify-center bg-background p-page">
      <section className="w-full max-w-sm space-y-6">
        <div className="flex items-center gap-3">
          <img
            src={ultronLogo}
            alt=""
            className="size-9 object-contain dark:invert"
          />
          <span className="text-xl font-semibold">Ultron</span>
        </div>

        <div className="space-y-2">
          <h1 className="section-heading">
            {error ? "Ultron couldn’t start" : "Preparing your workspace"}
          </h1>

          {error ? (
            <p role="alert" className="status-notice text-sm">
              {error}
            </p>
          ) : (
            <p role="status" className="text-caption">
              Starting the local service…
            </p>
          )}
        </div>

        {!error && (
          <div aria-hidden="true" className="animate-pulse space-y-3">
            <div className="h-3 w-2/3 rounded bg-muted" />
            <div className="h-20 rounded-xl border bg-card" />
            <div className="grid grid-cols-2 gap-3">
              <div className="h-16 rounded-xl border bg-card" />
              <div className="h-16 rounded-xl border bg-card" />
            </div>
          </div>
        )}

        {error && onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-80"
          >
            Retry startup
          </button>
        )}
      </section>
    </main>
  );
}
