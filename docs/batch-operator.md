# Prepare a Batch file for an assigned reader

Only for a verified **OpenAI Batch Responses** assignment, use this optional offline command. The preparation uses the undated settings from the assignment. Keep the two original files unchanged.

Extract the operator package and run the command from that folder. Keep only **Reader.zip** and **assignment.json** in the sibling **task** directory. Replace `EXPECTED_DIGEST` with the SHA-256 of **assignment.json** received separately. Check the source of the assignment and settings as described in **README.md**.

~~~sh
python -BS -m tools.batch_input --assignment ../task --assignment-sha256 EXPECTED_DIGEST --out ../prepared
~~~

Save the printed **Preparation SHA-256** separately. The output folder contains **input.jsonl** with one request per prompt and **prepared.json** with counts and digests. Nothing has been submitted. No API key, account or payment is needed for preparation. Actual processing may incur charges and requires separate authorization. Check the specific model's supported settings before any use. Retain the original input, assignment, digests and complete outcome files privately. The evaluator can verify them offline with **tools.batch_responses** in the full research checkout.
