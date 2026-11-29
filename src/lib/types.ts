export interface BackendConnection {
  baseUrl: string;
  sessionToken: string;
}

export interface Health {
  status: string;
  version: string;
  api_version: string;
  uptime_sec: number;
  ai_mode: string;
  capabilities: string[];
  subsystems: Record<string, unknown>;
}

export type EmptyPayload = Record<string, never>;

export interface CommandRequest {
  prompt: string;
  surface: "dashboard" | "hud";
}

export interface SystemStatusPayload {
  cpu_percent: number;
  ram_used_bytes: number;
  ram_total_bytes: number;
  battery_percent: number | null;
}

export interface CommandResponse {
  command_id: string;
  status:
    | "success"
    | "needs_input"
    | "requires_confirmation"
    | "accepted"
    | "unsupported"
    | "failed"
    | "outcome_unknown";
  intent: "SYSTEM_STATUS" | "UNKNOWN";
  reply: string;
  card_type:
    | "TEXT_REPLY"
    | "MUSIC_PLAYER"
    | "STARTUP_PROMPT"
    | "FILE_RESULTS"
    | "SYSTEM_STATUS"
    | "ACTION_PREVIEW"
    | "JOB_STATUS";
  payload: SystemStatusPayload | EmptyPayload;
}
