from typing import Literal

from pydantic import BaseModel, Field


class ProviderInput(BaseModel):
    provider: Literal["openai", "deepseek", "moonshot"]
    api_key: str = Field(default="", max_length=4096, repr=False, pattern=r"^[^\s]*$")


class ConfigInput(ProviderInput):
    model: str = Field(min_length=1, max_length=160, pattern=r"^\S+$")
