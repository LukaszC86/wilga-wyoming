# Third-party notice

The code in this repository is licensed under the MIT License (see `LICENSE`).

This server uses **Wilga**, a text-to-speech model and Python package by **lion-ai**:

- Model and package: https://huggingface.co/lion-ai/wilga, https://pypi.org/project/wilga/
- License: **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**,
  https://creativecommons.org/licenses/by-nc/4.0/
- Training data credited by the authors: Hi-Fi TTS (CC BY 4.0) and MC Speech (CC0).

The Docker image published from this repository contains the `wilga` package, and the server downloads the
Wilga models from Hugging Face on first start. Wilga's license therefore applies to the image and to any audio
workflow built on it: **non-commercial use only**, with attribution to lion-ai. The MIT license of this
repository does not change the license of Wilga.

The project logo (`assets/`) is original artwork made for this project and is covered by the MIT License.
