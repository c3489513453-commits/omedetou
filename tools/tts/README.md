# TTS evaluation tools

These tools prepare reproducible metadata for local Japanese TTS trials. They do not install or import a synthesis engine.

Keep candidate environments, model weights and generated audio under `.tts-trials/` or another ignored external directory. Never install an engine into the project `.venv` or `.venv-admin`.

The manifest records the untouched source text, the actual synthesis text, input hashes, engine and voice provenance, independent license facts and the versioned synthesis preset. A candidate remains `license_pending` unless commercial use, educational public-app use and generated-audio redistribution are all explicitly allowed.
