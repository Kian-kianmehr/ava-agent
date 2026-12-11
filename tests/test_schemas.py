import pytest
from pydantic import ValidationError
from app.schemas import PodcastRequest
def test_defaults():
 r=PodcastRequest(topic="تاریخچه هوش مصنوعی"); assert r.duration_minutes==20 and r.format=="single_host"
def test_duration_limit():
 with pytest.raises(ValidationError): PodcastRequest(topic="موضوع معتبر",duration_minutes=121)
