# ARASH AI Provider + Learning Hub — Zero-cost mode

This experimental connector is **not deployed to the ARASH website**. It is a learning-memory bridge for results generated using provider free website tiers.

## Free website workflow

| Provider | Free route | API status in this branch |
|---|---|---|
| Meshy | https://www.meshy.ai/ — limited free web credits | **Blocked**: API requires Pro or higher |
| Viggle | https://viggle.ai/ — limited free daily website credits | **Blocked**: API is pay-as-you-go after introductory credits |
| WaveSpeed | https://wavespeed.ai/ | **Disabled**: no verified no-cost generation route |
| KinemIQ | Not enabled | **Disabled**: official public API/free terms not verified |

Current official pricing notes:
- Meshy Free includes 100 monthly web credits, but Free accounts cannot create API keys; API access requires a paid plan. See https://help.meshy.ai/en/articles/15696428-what-is-included-on-the-free-plan and https://docs.meshy.ai/en/api/pricing.
- Viggle website has a free tier with daily-refreshing credits. Its API has 100 introductory credits, then pay-as-you-go at $0.01/credit. This branch blocks API submissions to prevent accidental charges. See https://viggle.ai/pricing and https://docs.viggle.ai/v1/introduction.

## Zero-cost safety policy

- All API submissions are disabled in this branch, even if API keys exist.
- No automatic paid generation, retries, subscriptions, credit purchases or cloud GPU jobs.
- No provider API keys are needed for the free website workflow.
- Use only free website credits; stop when the site asks for payment or an upgrade.
- Never put passwords, API keys, or session cookies into ARASH or GitHub.
- KinemIQ and WaveSpeed remain disabled until a genuinely free route is verified.
- Provider outputs are recorded as **unapproved**. They become reusable experiences only after human review.
- ARASH stores prompts, settings, result metadata, failure notes and approved references—not provider model weights or proprietary internals.

## Record a free website result

After generating something manually on a provider website, record its details:

```bash
python tools/ai_providers/arash_provider_hub.py record \
  --provider meshy --task image-to-3d --prompt "full-body female character" \
  --settings '{"format":"glb","source":"free-web"}' \
  --response '{"artifact_name":"character.glb"}' \
  --outcome success --notes "Awaiting visual and rig QA"
```

For Viggle, replace `--provider meshy` with `--provider viggle` and use task `image-to-video`.

Approve only after checking the actual output:

```bash
python tools/ai_providers/arash_provider_hub.py approve --id YOUR_RECORD_ID --score 5 \
  --notes "Visual QA passed; proportions and motion acceptable"
```

Retrieve approved experiences:

```bash
python tools/ai_providers/arash_provider_hub.py recommend --task "character"
```

## Learning model

1. Generate with the provider's free website tier.
2. Record the prompt, settings, output filename/metadata and any failure notes.
3. Keep the record unapproved until visual/technical QA.
4. Approve only good outputs; future ARASH tasks can retrieve those workflows.
5. Keep failed attempts as negative history, not positive examples.

This is experience retrieval/reuse, not fine-tuning or transfer of the provider's model weights.

## Local checks

```bash
python -m unittest tests.test_arash_provider_hub -v
```


## Mobile intake: connect a free website result to ARASH memory

The branch now includes a GitHub Actions form so a result made on Meshy or Viggle can be recorded from a phone without running Python locally.

1. Open the repository **Actions** tab.
2. Select **ARASH Free Provider Result Intake**.
3. Tap **Run workflow** and select branch `feat/arash-provider-learning-hub`.
4. Enter the provider, task, exact prompt, optional public HTTPS result link, settings JSON, outcome and QA notes.
5. Run the workflow. It validates the submission and appends it to `ARASH_PROVIDER_EXPERIENCES.jsonl` on this experimental branch.

Important:
- This form records metadata and a link; it does not fetch private files from Meshy/Viggle or trigger generation on those sites.
- Only Meshy and Viggle are accepted by this zero-cost intake. Stop if either website asks for payment or an upgrade.
- Every intake remains **unapproved**. Review the actual output first; failed results can also be stored as negative experience.
- Do not enter passwords, API keys, access tokens, session cookies or private download links.
- Nothing is deployed to the ARASH public website, and all provider API generation remains blocked.
