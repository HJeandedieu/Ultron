import { CardContent } from "../ui/card";
import type { SystemStatusPayload } from "@/lib/types";

type SystemStatusCardProps = {
  payload: SystemStatusPayload;
};

export function SystemStatusCard({ payload }: SystemStatusCardProps) {
  return (
    <CardContent>
      <p>CPU Usage: {payload.cpu_percent.toFixed(1)}%</p>

      <p>
        RAM: {(payload.ram_used_bytes / 1024 ** 3).toFixed(2)}
        {" / "}
        {(payload.ram_total_bytes / 1024 ** 3).toFixed(2)} GiB
      </p>

      <p>
        Battery:{" "}
        {payload.battery_percent !== null
          ? `${payload.battery_percent}%`
          : "Unavailable"}
      </p>
    </CardContent>
  );
}
