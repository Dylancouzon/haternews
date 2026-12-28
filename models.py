"""Small, fixed CPU models packaged with the function."""

from functools import lru_cache
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from engine import assets


@lru_cache(2)
def load(name):
    t = Tokenizer.from_file(str(assets / (name + ".json")))
    t.enable_truncation(max_length=96)
    t.enable_padding()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    return t, ort.InferenceSession(
        str(assets / (name + ".onnx")), options, providers=["CPUExecutionProvider"]
    )


def predict(model, items):
    t, m = load(model)
    batch = t.encode_batch(items)
    attrs = {
        "input_ids": "ids",
        "attention_mask": "attention_mask",
        "token_type_ids": "type_ids",
    }
    feed = {
        i.name: np.array([getattr(b, attrs[i.name]) for b in batch], dtype=np.int64)
        for i in m.get_inputs()
    }
    return m.run(None, feed)[0].reshape(-1)


def cross(q, texts):
    return predict("tiny", [(q, text) for text in texts]).tolist()
