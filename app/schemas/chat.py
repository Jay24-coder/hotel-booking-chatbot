from pydantic import BaseModel, model_validator, Field
from typing import Optional, Literal, List


class CardItemActions(BaseModel):
    type: Literal["link", "postback"]
    text: str
    url: Optional[str] = Field(None, serialization_alias='uri')
    payload: Optional[str] = None

    @model_validator(mode='after')
    def validate_url_or_payload(self):
        if self.type == "link" and not self.url:
            raise ValueError("URL must be provided for link type actions")
        if self.type == "postback" and not self.payload:
            raise ValueError(
                "Payload must be provided for postback type actions")
        if self.url and self.payload:
            raise ValueError(
                "Only one of url or payload should be provided, not both")
        return self


class CardItem(BaseModel):
    media_url: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    actions: Optional[List[CardItemActions]] = None


class CardContentAttributes(BaseModel):
    items: List[CardItem]


class Card(BaseModel):
    content: str
    content_type: Optional[str] = None
    content_attributes: Optional[CardContentAttributes] = None
    private: Optional[bool] = None
