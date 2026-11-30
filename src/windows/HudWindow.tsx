import { useEffect, useState } from "react";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { ApiError, postCommand } from "@/lib/api";
import type { CommandResponse, SystemStatusPayload } from "@/lib/types";
import { useBackendEvents } from "@/hooks/useBackendEvents";

import { MonitorActivity } from "lucide-react";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { SystemStatusCard } from "@/components/layout/SystemStatusCard";

type RequestState =
  | { status: "initial" }
  | { status: "processing" }
  | { status: "processed"; response: CommandResponse }
  | {
      status: "persistence_failed";
      response: CommandResponse;
      error: string;
    }
  | { status: "failed"; error: string };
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

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();

    const trimmedPrompt = prompt.trim();

    if (!trimmedPrompt || requestStatus.status == "processing") {
      return;
    }

    setRequestStatus({ status: "processing" });

    try {
      const response = await postCommand({
        prompt: trimmedPrompt,
        surface: "hud",
      });

      setRequestStatus({ status: "processed", response });
    } catch (error: unknown) {
      if (
        error instanceof ApiError &&
        error.code === "ACTIVITY_SAVE_FAILED" &&
        error.commandResult
      ) {
        setRequestStatus({
          status: "persistence_failed",
          response: error.commandResult,
          error: error.message,
        });
      } else {
        setRequestStatus({
          status: "failed",
          error:
            error instanceof Error
              ? error.message
              : "An unexpected error occurred",
        });
      }
    }
  }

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
    <section>
      <h1>Ultron HUD</h1>
      <form onSubmit={handleSubmit}>
        <label htmlFor="commandPrompt">Command</label>
        <input
          id="commandPrompt"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          type="text"
          maxLength={4000}
        />
        <button
          type="submit"
          disabled={requestStatus.status === "processing" || !prompt.trim()}
        >
          Submit
        </button>
      </form>
      <div role="status" aria-live="polite">
        {requestStatus.status === "processing" && "Running…"}
        {completedResponse?.reply}
      </div>

      {(requestStatus.status === "failed" ||
        requestStatus.status === "persistence_failed") && (
        <p role="alert">
          {requestStatus.status === "persistence_failed" && "Database error — "}
          {requestStatus.error}
        </p>
      )}

      {completedResponse?.status === "success" &&
        completedResponse.card_type === "SYSTEM_STATUS" &&
        isSystemStatusPayload(completedResponse.payload) && (
          <Card>
            <CardHeader>
              <CardTitle>
                <MonitorActivity />
                <span>System status</span>
              </CardTitle>
            </CardHeader>
            <SystemStatusCard payload={completedResponse.payload} />
          </Card>
        )}

      <p role="status">Live updates: {eventsStatus}</p>

      {eventsError && <p role="alert">{eventsError}</p>}
    </section>
  );
}

export { HudWindow };
