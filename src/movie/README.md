# ARASH MOVIE foundation

ARASH MOVIE is a separate film-project orchestrator. It does not change the website UI or the ARASH ANIMATION page.

- `story-planner.js` converts a Persian/English story into deterministic scene beats.
- `movie-project.js` builds an editable film timeline and a render manifest with format, codec, dimensions and required production stages.
- `tests/movie-project.test.js` covers Persian scene splitting, basic action/location labels, timeline arithmetic and validation.

Current status: screenplay/timeline planning foundation only. It does not generate character assets, environments, full performances, sound, edits or an MP4. No provider is dispatched and no generation job is submitted.

Run `npm test` with Node.js 20+.
