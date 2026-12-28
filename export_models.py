from huggingface_hub import snapshot_download
from pathlib import Path

import shutil, numpy as np
from safetensors.numpy import load_file

out = Path("model_assets")
out.mkdir(exist_ok=True)


def files(name, repo, rev, weights):
    p = Path(
        snapshot_download(
            repo, revision=rev, allow_patterns=["*.json", "vocab.txt", weights]
        )
    )
    shutil.copyfile(p / "tokenizer.json", out / (name + ".json"))
    return p


p = files(
    "dense",
    "minishlab/potion-retrieval-32M",
    "6fc8051fab2a1e0ee76689cf08c853792ac285e7",
    "model.safetensors",
)
np.save(
    out / "dense.npy",
    load_file(str(p / "model.safetensors"))["embeddings"][:, :256].astype("f2"),
)
p = files(
    "tiny",
    "Xenova/ms-marco-MiniLM-L-2-v2",
    "b84c4fa7efd7b4801931e75773c940f002a494f5",
    "onnx/model_quantized.onnx",
)
shutil.copyfile(p / "onnx/model_quantized.onnx", out / "tiny.onnx")
