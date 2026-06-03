from pydantic import BaseModel, Field
from typing import Optional


class GenerateOTPRequest(BaseModel):
    user_id: int
    messenger_type: str
    messenger_user_id: str
    request_id: str = ""
    client_ip: str = ""


class GenerateOTPResponse(BaseModel):
    status: str
    message: str = ""


class VerifyOTPRequest(BaseModel):
    user_id: int
    otp_code: str = Field(..., min_length=6, max_length=6)
    messenger_type: str
    request_id: str = ""


class VerifyOTPResponse(BaseModel):
    status: str
    message: str = ""


class ErrorResponse(BaseModel):
    status: str = "error"
    error: str
    message: str
