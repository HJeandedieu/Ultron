from pydantic import BaseModel

class TrackingSchema(BaseModel):
    enabled: bool