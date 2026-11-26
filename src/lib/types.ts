export interface BackendConnection {
    baseUrl: string;
    sessionToken: string;
}

export interface Health {
    status: string;
    version: string;
    api_version: string;
    uptime_sec: string;
    ai_mode: string;
    capabilities: string[];
    subsystems: Record<string, unknown>;
}