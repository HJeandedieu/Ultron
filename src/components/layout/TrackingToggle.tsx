import { useEffect, useState } from "react";
import type { Tracking } from "@/lib/types";
import { getTracking, updateTracking } from "@/lib/api";
import { Toggle } from "../ui/toggle";
import { ToggleRight, ToggleLeft } from "lucide-react";

type TrackingState = 
    | {status: "loading"}
    | {status: "saving"}
    | {status: "success"}
    | {status: "error", details: string}

export function TrackingToggle(){
    const [trackingState, setTrackingState] = useState<TrackingState | null>(null)
    const [ value, setValue ] = useState<Tracking>({enabled: false})
    useEffect(() => {
    const fetchTracking = async () => {
        setTrackingState({ status: "loading" });
        try {
            const response = await getTracking();
            setValue(response);
            setTrackingState({ status: "success" });
        } catch (error: unknown) {
            setTrackingState({
                status: "error",
                details: error instanceof Error ? error.message : "Failed to load tracking",
            });
        }
    };

    fetchTracking();
}, []);

    async function handleToggle(pressedValue: boolean) {
        setTrackingState({status: "saving"})
        try{
            const new_value = await updateTracking({enabled: pressedValue})

            setValue({enabled: new_value.enabled})
            setTrackingState({status: "success"})
        } catch(error: unknown){
            setTrackingState({
                status: "error",
                details: error instanceof Error ? error.message : "Failed to update tracking"
            })
        }
    }


    return(
        <div>
            <span>Activity Tracking:</span> <br />
            <Toggle
            disabled={(trackingState?.status == "loading" || trackingState?.status == "saving") ? true : false}
            pressed={value.enabled}
            onPressedChange={handleToggle}
            >
                {
                    trackingState?.status == "success" && (
                        value.enabled == true ? <ToggleRight /> : <ToggleLeft />
                    )
                }
            </Toggle>
            {
                trackingState?.status == "error" && (
                    <span>{trackingState.details}</span>
                )
            }
        </div>
    )
}