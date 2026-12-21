from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    message: str = Field(..., max_length=2000, description="Natural-language user prompt")

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Message must not be empty or whitespace-only.")
        return value.strip()