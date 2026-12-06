# Felix caption archive

Runs scripts/archive_felix_transcripts.py through Windows Task Scheduler: MarketBrief-Felix-Transcript-Archive. Hourly, maximum 20 caption attempts, four seconds between requests, no overlapping runs. Daily refresh enumerates the public Videos, Shorts and Streams channel tabs. Run missed work when Windows is available. PC must be on and the user session available; this is not a Contabo service.

Private storage: %LOCALAPPDATA%/MarketBriefDaily/InvestmentHub/felix-transcript-archive. catalog.sqlite indexes discovered video IDs, titles, available publication dates, retrieval status and caption versions. Missing publication dates remain null; discovery time is not substituted as publication time. transcripts/<video-id>/<hash>.json contains timestamped segments, language, auto-caption flag and retrieval time; matching .txt exports are readable. Existing downloaded Felix captions are reused. Hashes prevent duplicate versions. Catalog is authoritative if a run is interrupted. No audio/video download or speech recognition.

Initial catalog: 221 Videos, 20 Shorts, 122 Streams (363 distinct entries at initial check). Public listings may be incomplete. Private, removed, member-only, restricted or captionless videos are not guaranteed. Do not bypass restrictions. Missing captions are recorded for a later retry, not invented. Rate-limit/block errors stop the current batch; unavailable entries retry after seven days. New captions are not reinterpreted as historic trade-time evidence.

No AI SDK, reasoning provider, credentials, broker, trading or risk modules are imported. Downloads consume internet bandwidth/disk, not GLM/Codex inference tokens. Existing separate daily AI research is unchanged and can still use its own token budget. The complete archive is local; it is not silently represented as uploaded to Contabo. No Felix chart-pattern trading model was added.

Validation: duplicate catalog insert, duplicate caption hash, text export and wrong-channel rejection checked in a temporary database. Runtime state inspected read-only while the scheduled task was running.

User-authorized accelerated backfill: 0.5-second pauses, process the entire pending catalog per run (limit 10,000). Stop on blocking/rate limits; no parallel requests or restriction bypass. Task updated to use this batch limit.
