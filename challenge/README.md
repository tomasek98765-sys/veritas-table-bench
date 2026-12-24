# Gauge corrections · v1

The ten fictional stations report signed changes in water level in metres. Each language has four answer–conflict pairs and two unknowns. Each pair changes only the current ID or the full station name. Disregard a withdrawn ID or a comparison name only when the question explicitly tells you to do so.

The questions test whether a reader can apply corrections, distinguish a missing longer name from a known prefix, and preserve the sign and precision of small changes. The structured track already supplies the current selectors. Use the text track to test interpretation of corrections.

This CSV suite is frozen separately from the main benchmark. Keep its results separate and report counts because each language has only ten questions. From the project root, run `python -m veritas check --suite challenge` to validate the references. Verify the frozen inputs with `(cd challenge && sha256sum -c SHA256SUMS)`.
