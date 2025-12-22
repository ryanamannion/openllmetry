import json

import pytest
from pydantic import BaseModel, ConfigDict
from opentelemetry.instrumentation.anthropic.utils import JSONEncoder


def test_json_encoder_all_fields_serializable():

    class Joke(BaseModel):
        setup: str
        punchline: str

    test_joke = Joke(
        setup="Why did the chicken cross the road?",
        punchline="To get to the other side!"
    )

    json_str = json.dumps(test_joke, cls=JSONEncoder)
    assert json_str == '{"setup": "Why did the chicken cross the road?", "punchline": "To get to the other side!"}'
    val_loaded = json.loads(json_str)
    assert isinstance(val_loaded, dict)
    assert isinstance(val_loaded['setup'], str)
    assert isinstance(val_loaded['punchline'], str)


def test_json_encoder_arbitrary_class():

    class MetadataClass:
        def __init__(self, data: dict):
            self.data = data

        def __str__(self):
            return f"MetadataClass object at {id(self)}"

    class Joke(BaseModel):
        setup: str
        punchline: str

        # This field will be serialized with str()
        metadata: MetadataClass

        model_config = ConfigDict(
            arbitrary_types_allowed=True
        )

    test_joke = Joke(
        setup="Why did the chicken cross the road?",
        punchline="To get to the other side!",
        metadata=MetadataClass({"is_test": True})
    )

    json_str = json.dumps(test_joke, cls=JSONEncoder)

    assert isinstance(json_str, str)
    val_loaded = json.loads(json_str)
    assert isinstance(val_loaded, dict)
    assert isinstance(val_loaded['setup'], str)
    assert isinstance(val_loaded['punchline'], str)
    assert isinstance(val_loaded['metadata'], str)
    assert val_loaded['metadata'].startswith("MetadataClass object at")


def test_json_encoder_non_pydantic_class():
    class NonPydanticClassJoke:

        def __init__(self, setup: str, punchline: str):
            self.setup = setup
            self.punchline = punchline

        def model_dump(self):
            # Will raise TypeError if we incorrectly assume it is a pydantic
            # BaseModel instance and pass `mode` kwarg to it
            return {"setup": self.setup, "punchline": self.punchline}

    test_joke = NonPydanticClassJoke(
        setup="Why did the chicken cross the road?",
        punchline="To get to the other side!"
    )

    with pytest.raises(TypeError):
        _ = test_joke.model_dump(mode="json")

    json_str = json.dumps(test_joke, cls=JSONEncoder)
    assert isinstance(json_str, str)


if __name__ == "__main__":
    pytest.main([__file__])
