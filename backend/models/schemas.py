from pydantic import BaseModel
from typing import List, Optional


class ThaiToThSLRequest(BaseModel):
    text: str


class ThaiToThSLResponse(BaseModel):
    inputText: str
    glosses: List[str]
    videoUrl: str
    notFound: Optional[List[str]] = None
    missingMessage: Optional[str] = None


class SignCandidate(BaseModel):
    gloss: str
    text: str
    score: float  # relative similarity among the candidates (sums to 1)
    meaning: Optional[str] = None       # English meaning (tells senses apart)
    referenceUrl: Optional[str] = None  # e-TSL dictionary video of this sign
    personal: bool = False              # matched one of the user's own examples


class RecognizedSign(BaseModel):
    startSec: float
    endSec: float
    gloss: str
    text: str
    score: float
    candidates: List[SignCandidate]


class ThSLToThaiResponse(BaseModel):
    text: str
    confidence: Optional[float] = None
    glosses: List[str] = []
    signs: List[RecognizedSign] = []
    framesProcessed: int = 0
    warnings: List[str] = []


class SignEntry(BaseModel):
    gloss: str
    text: str
    english: Optional[str] = None
    meaning: Optional[str] = None
    referenceUrl: Optional[str] = None
    personalCount: int = 0


class PersonalSignResponse(BaseModel):
    gloss: str
    count: int


class TestClipResponse(BaseModel):
    id: str
    words: List[str]
