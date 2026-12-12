import { useEffect, useRef, useState } from "react";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { ApiError, RequestError, postCommand } from "@/lib/api";
import type { CommandResponse, SystemStatusPayload } from "@/lib/types";
import { useBackendEvents } from "@/hooks/useBackendEvents";

import { MonitorActivity, ArrowUp, X } from "lucide-react";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { SystemStatusCard } from "@/components/layout/SystemStatusCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import ultronLogo from "@/assets/logos/ultron-logo-transparent-black.png";

type RequestState =
  | { status: "initial" }
  | { status: "processing" }
  | { status: "processed"; response: CommandResponse }
  | {
      status: "persistence_failed";
      response: CommandResponse;
      error: string;
    }
  | { status: "failed"; error: string }
  | {
      status: "outcome_unknown";
      prompt: string;
      error: string;
    };
function isSystemStatusPayload(
  payload: CommandResponse["payload"],
): payload is SystemStatusPayload {
  return (
    typeof payload.cpu_percent === "number" &&
    typeof payload.ram_used_bytes === "number" &&
    typeof payload.ram_total_bytes === "number" &&
    (payload.battery_percent === null ||
      typeof payload.battery_percent === "number")
  );
}

function HudWindow() {
  const [prompt, setPrompt] = useState("");
  const [requestStatus, setRequestStatus] = useState<RequestState>({
    status: "initial",
  });
  const inputRef = useRef<HTMLInputElement>(null);
  const submittingRef = useRef(false);

  const outcomeUnknown = requestStatus.status === "outcome_unknown";

  const processing = requestStatus.status === "processing";

  async function hideHud() {
    try {
      await getCurrentWindow().hide();
    } catch (error) {
      console.error("Could not hide HUD:", error);
    }
  }

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();

    const trimmedPrompt = prompt.trim();

    if (
      !trimmedPrompt ||
      submittingRef.current ||
      processing ||
      outcomeUnknown
    ) {
      return;
    }

    submittingRef.current = true;
    setRequestStatus({ status: "processing" });

    try {
      const response = await postCommand({
        prompt: trimmedPrompt,
        surface: "hud",
      });

      setRequestStatus({
        status: "processed",
        response,
      });
    } catch (error: unknown) {
      const message =
        error instanceof Error
          ? error.message
          : "Command result could not be confirmed.";

      if (error instanceof ApiError && error.commandResult) {
        if (error.code === "ACTIVITY_SAVE_FAILED") {
          setRequestStatus({
            status: "persistence_failed",
            response: error.commandResult,
            error: message,
          });
        } else {
          setRequestStatus({
            status: "processed",
            response: error.commandResult,
          });
        }

        return;
      }

      if (error instanceof RequestError && !error.mayHaveBeenSent) {
        setRequestStatus({
          status: "failed",
          error: `The command was not submitted. ${message}`,
        });

        return;
      }

      if (
        error instanceof ApiError &&
        (error.status === 401 || error.status === 422)
      ) {
        setRequestStatus({
          status: "failed",
          error: `The command was rejected without execution. ${message}`,
        });

        return;
      }

      if (error instanceof ApiError && error.code === "SYSTEM_STATUS_FAILED") {
        setRequestStatus({
          status: "failed",
          error: message,
        });

        return;
      }

      setRequestStatus({
        status: "outcome_unknown",
        prompt: trimmedPrompt,
        error: message,
      });
    } finally {
      submittingRef.current = false;
    }
  }

  useEffect(() => {
    const hud = getCurrentWindow();
    let disposed = false;
    let unlisten: (() => void) | undefined;

    inputRef.current?.focus();

    void hud
      .onFocusChanged(({ payload: focused }) => {
        if (focused && !disposed) {
          inputRef.current?.focus();
        }
      })
      .then((stopListening) => {
        if (disposed) {
          stopListening();
        } else {
          unlisten = stopListening;
        }
      })
      .catch((error) => {
        console.error("Could not register HUD focus listenere:", error);
      });

    return () => {
      disposed = true;
      unlisten?.();
    };
  }, []);

  const completedResponse =
    requestStatus.status === "processed" ||
    requestStatus.status === "persistence_failed"
      ? requestStatus.response
      : null;

  const { status: eventsStatus, error: eventsError } = useBackendEvents(
    (event) => {
      console.log("Backend event:", event.event, event.event_id);
    },
  );
  return (
    <div
      className="hud-overlay"
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          void hideHud();
        }
      }}
    >
      <section className="hud-panel" aria-labelledby="hud-heading">
        <header className="flex items-center justify-between gap-3 border-b px-5 py-3">
          <div className="flex items-center gap-2">
            <img
              src={ultronLogo}
              alt=""
              className="size-6 object-contain dark:invert"
            />
            <h1 id="hud-heading" className="text-sm font-semibold">
              Ultron
            </h1>
          </div>

          <div className="flex items-center gap-2">
            <span role="status" className="text-caption">
              {processing
                ? "Working…"
                : outcomeUnknown
                  ? "Outcome unknown"
                  : eventsStatus === "connected"
                    ? "Connected"
                    : eventsStatus === "disconnected"
                      ? "Disconnected"
                      : "Connecting…"}
            </span>

            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label="Hide HUD"
              onClick={() => void hideHud()}
            >
              <X aria-hidden="true" />
            </Button>
          </div>
        </header>

        <div className="min-h-0 space-y-4 overflow-y-auto p-5">
          <form onSubmit={handleSubmit} className="space-y-2">
            <label htmlFor="commandPrompt" className="sr-only">
              Command
            </label>

            <div className="flex items-center gap-2">
              <Input
                ref={inputRef}
                id="commandPrompt"
                value={prompt}
                onChange={(event) => setPrompt(event.target.value)}
                placeholder="Ask Ultron to do something..."
                maxLength={4000}
                readOnly={processing}
                autoComplete="off"
                className="h-11 flex-1"
              />

              <Button
                type="submit"
                size="icon"
                aria-label="Run command"
                disabled={processing || outcomeUnknown || !prompt.trim()}
                className="size-11"
              >
                <ArrowUp aria-hidden="true" />
              </Button>
            </div>

            <p className="text-caption">Try "Check system status"</p>
          </form>

          <div role="status" aria-live="polite" className="text-sm">
            {processing && (
              <div className="space-y-2">
                <p>Running your command...</p>
                <div
                  aria-hidden="true"
                  className="h-1 animate-pulse rounded bg-muted"
                />
              </div>
            )}

            {completedResponse?.reply}
          </div>

          {(requestStatus.status === "failed" ||
            requestStatus.status === "persistence_failed") && (
            <p role="alert" className="status-notice text-sm">
              {requestStatus.status === "persistence_failed" &&
                "The result is shown, but history could not be saved. "}
              {requestStatus.error}
            </p>
          )}

          {requestStatus.status === "outcome_unknown" && (
            <section
              role="alert"
              aria-labelledby="unknonw-outcome-heading"
              className="status-notice flex-col gap-3"
            >
              <div className="space-y-1">
                <h2 id="unknown-outcome-heading" className="text-sm">
                  Outcome unknown
                </h2>

                <p className="text-sm">
                  Ultron did not receive a confirmed result. The command may
                  have completed or may still be running.
                </p>
              </div>

              <div className="w-full min-w-0 rounded-lg border p-3">
                <p className="text-caption">Submitted command</p>
                <p className="mt-1 wrap-break-word text-sm">
                  {requestStatus.prompt}
                </p>
              </div>

              <p className="text-caption">{requestStatus.error}</p>

              <p className="text-sm">
                Check activity and the actual result before repeating this
                command. Reconnecting does not confirm its outcome.
              </p>

              <Button
                type="button"
                variant="outline"
                className="h-auto max-w-full whitespace-normal py-2 text-left"
                onClick={() => {
                  setRequestStatus({ status: "initial" });
                  inputRef.current?.focus();
                }}
              >
                I've checked - enable a new command
              </Button>
            </section>
          )}

          {completedResponse?.status === "success" &&
            completedResponse.card_type === "SYSTEM_STATUS" &&
            isSystemStatusPayload(completedResponse.payload) && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <MonitorActivity aria-hidden="true" className="size-4" />
                    System status
                  </CardTitle>
                </CardHeader>
                <SystemStatusCard payload={completedResponse.payload} />
              </Card>
            )}

          {eventsError && (
            <p role="status" className="text-caption">
              {eventsError}
            </p>
          )}
        </div>

        <footer className="flex flex-wrap items-center justify-between gap-2 border-t px-5 py-3 text-xs text-muted-foreground">
          <span>
            <kbd>Esc</kbd> Hide
          </span>
          <span>
            {processing
              ? "Hiding does not cancel the command"
              : outcomeUnknown
                ? "Check the previous outcome before continuing"
                : "Enter to run"}
          </span>
        </footer>
      </section>
    </div>
  );
}

export { HudWindow };
