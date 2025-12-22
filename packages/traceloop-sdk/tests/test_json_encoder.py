import json
from pathlib import Path

import pytest
from opentelemetry.semconv_ai import SpanAttributes
from pydantic import BaseModel, ConfigDict
from traceloop.sdk.decorators import task
from traceloop.sdk.utils.json_encoder import JSONEncoder


def test_json_encoder_task(exporter, recwarn):

    class TestValue(BaseModel):
        value: int

    @task(name="test_task")
    def test_method(a: TestValue, b: TestValue):
        return TestValue(value=a.value + b.value)

    result = test_method(TestValue(value=2), TestValue(value=3))

    assert result.value == 5

    spans = exporter.get_finished_spans()
    assert len(spans) == 1
    span = spans[0]
    entity_input = span.attributes[SpanAttributes.TRACELOOP_ENTITY_INPUT]
    entity_output = span.attributes[SpanAttributes.TRACELOOP_ENTITY_OUTPUT]
    assert isinstance(entity_input, str)
    assert isinstance(entity_output, str)
    assert json.loads(entity_input) == {
        "args": [{"value": 2}, {"value": 3}], "kwargs": {}
    }
    assert json.loads(entity_output) == {"value": 5}

    for warning in recwarn:
        file = Path(warning.filename)
        if file.name == "json_encoder.py" and "`json` method is deprecated" in str(warning.message):
            pytest.fail(f"Deprecation warning found: {warning.message}")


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
    print(json_str)
