import { invoke } from "@tauri-apps/api/core";
import type {
  BackendConnection,
  Health,
  CommandRequest,
  CommandResponse,
  Activity,
  Tracking,
  StartupApp,
} from "./types";

let connectionPromise: Promise<BackendConnection> | undefined;

export function getConnection(): Promise<BackendConnection> {
  if (!connectionPromise) {
    connectionPromise = invoke<BackendConnection>(
      "get_backend_connection",
    ).catch(() => {
      connectionPromise = undefined;

      throw new Error(
        "Could not obtain backend connection details. Open Ultron through Tauri.",
      );
    });
  }

  return connectionPromise;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isCommandResponse(value: unknown): value is CommandResponse {
  if (!isRecord(value)) return false;

  return (
    typeof value.command_id === "string" &&
    typeof value.reply === "string" &&
    ["success", "unsupported", "failed"].includes(String(value.status)) &&
    ["SYSTEM_STATUS", "UNKNOWN"].includes(String(value.intent)) &&
    ["SYSTEM_STATUS", "TEXT_REPLY"].includes(String(value.card_type)) &&
    isRecord(value.payload)
  );
}

export class ApiError extends Error {
  readonly status: number;
  readonly code?: string;
  readonly commandResult?: CommandResponse;

  constructor(
    status: number,
    message: string,
    code?: string,
    commandResult?: CommandResponse,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.commandResult = commandResult;
  }
}

export class RequestError extends Error {
  readonly mayHaveBeenSent: boolean;

  constructor(message: string, mayHaveBeenSent: boolean) {
    super(message);
    this.name = "RequestError";
    this.mayHaveBeenSent = mayHaveBeenSent;
  }
}

async function createApiError(response: Response): Promise<ApiError> {
  if (response.status === 401) {
    return new ApiError(
      response.status,
      "Authentication failed. Restart Ultron and try again.",
    );
  }

  let body: unknown;

  try {
    body = await response.json();
  } catch {
    return new ApiError(
      response.status,
      `Backend request failed with HTTP ${response.status}.`,
    );
  }

  const detail = isRecord(body) ? body.detail : undefined;

  if (isRecord(detail)) {
    return new ApiError(
      response.status,
      typeof detail.message === "string"
        ? detail.message
        : `Backend request failed with HTTP ${response.status}.`,
      typeof detail.code === "string" ? detail.code : undefined,
      isCommandResponse(detail.command_result)
        ? detail.command_result
        : undefined,
    );
  }

  return new ApiError(
    response.status,
    typeof detail === "string"
      ? detail
      : response.status === 422
        ? "Invalid command input. Enter between 1 and 4,000 characters."
        : `Backend request failed with HTTP ${response.status}.`,
  );
}

export async function apiRequest<T>(
  path: string,
  method: "POST" | "GET" | "PUT",
  body?: unknown,
): Promise<T> {
  const controller = new AbortController();
  let mayHaveBeenSent = false;

  const timeout = window.setTimeout(() => {
    controller.abort();
  }, 5000);

  try {
    const connection = await getConnection();
    controller.signal.throwIfAborted();

    const headers: Record<string, string> = {
      "X-Ultron-Token": connection.sessionToken,
      Accept: "application/json",
    };

    if (body !== undefined) {
      headers["Content-Type"] = "application/json";
    }

    const serializedBody =
      body !== undefined ? JSON.stringify(body) : undefined;

    controller.signal.throwIfAborted();

    mayHaveBeenSent = true;

    const response = await fetch(`${connection.baseUrl}${path}`, {
      method,
      headers,
      body: serializedBody,
      signal: controller.signal,
      credentials: "omit",
      cache: "no-store",
      redirect: "error",
    });

    if (!response.ok) {
      throw await createApiError(response);
    }

    return (await response.json()) as T;
  } catch (error: unknown) {
    if (error instanceof ApiError) {
      throw error;
    }

    const message = controller.signal.aborted
      ? "The backend request timed out."
      : error instanceof TypeError
        ? "The connection failed before a result could be received."
        : error instanceof Error
          ? error.message
          : "An unexpected request error occured.";

    throw new RequestError(message, mayHaveBeenSent);
  } finally {
    window.clearTimeout(timeout);
  }
}

export function getHealth(): Promise<Health> {
  return apiRequest<Health>("/api/health", "GET");
}

export async function postCommand(
  request: CommandRequest,
): Promise<CommandResponse> {
  const response = await apiRequest<unknown>("/api/command", "POST", request);

  if (!isCommandResponse(response)) {
    throw new RequestError(
      "The backend returned an unrecognised command result.",
      true,
    );
  }

  return response;
}

export function getActivityLog(): Promise<Activity[]> {
  return apiRequest<Activity[]>("/api/logs", "GET");
}

export function getTracking(): Promise<Tracking> {
  return apiRequest<Tracking>("/api/settings/tracking", "GET");
}

export function updateTracking(value: Tracking): Promise<Tracking> {
  return apiRequest<Tracking>("/api/settings/tracking", "PUT", value);
}

export function getStartupApps(): Promise<StartupApp[]> {
  return apiRequest<StartupApp[]>("/api/startup/apps", "GET");
}

export function toggleStartupApp(
  appId: number,
  enabled: boolean,
): Promise<StartupApp> {
  return apiRequest<StartupApp>("/api/startup/toggle", "POST", {
    app_id: appId,
    enabled,
  });
}

export function dismissStartupApp(appId: number): Promise<StartupApp> {
  return apiRequest<StartupApp>(
    `/api/startup/suggestions/${appId}/dismiss`,
    "POST",
    {},
  );
}
