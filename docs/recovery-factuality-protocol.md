# Pashto completion and guarded-fallback recovery check

Run the same local Qwen3.5 4B GGUF checkpoint and production guarded-summary
entry point as in the blind pilot. Use Short and each passage's declared
language. Replay its seven fallbacks. Run seven fresh originals once, with
three Pashto and two Dari cases plus English and Urdu controls. The model
receives only each source and the language setting. Review reference facts
after collection. Record any generation failure and grade displayed
factuality and main-point coverage independently.

Use the prior provisional target rates on the fresh set. On seven passages,
zero observed factual errors, at most two fallbacks, and at least six
displayed outputs covering the main point satisfy these rates. This targeted
check complements the larger blind pilot. Independent language review and
broader validation remain necessary before release.
