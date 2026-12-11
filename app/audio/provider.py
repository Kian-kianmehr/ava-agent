from typing import Protocol
from pydantic import BaseModel
class VoiceCapabilities(BaseModel): available:bool; languages:list[str]=[]; supports_multiple_speakers:bool=False
class AudioSegment(BaseModel): speaker:str; text:str; index:int
class AudioArtifact(BaseModel): path:str; duration_seconds:float; content_type:str="audio/mpeg"
class TTSProvider(Protocol):
 async def capabilities(self)->VoiceCapabilities: ...
 async def synthesize(self,segments:list[AudioSegment],*,voice_map:dict[str,str])->AudioArtifact: ...
class UnavailableTTS:
 async def capabilities(self)->VoiceCapabilities: return VoiceCapabilities(available=False)
 async def synthesize(self,segments:list[AudioSegment],*,voice_map:dict[str,str])->AudioArtifact: raise RuntimeError("No TTS provider configured; audio generation unavailable.")
