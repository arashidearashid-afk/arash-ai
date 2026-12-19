# ARASH MOVIE foundation

ARASH MOVIE is a separate film-project orchestrator. It does not change the website UI or the ARASH ANIMATION page.

- `story-planner.js` converts a Persian/English story into deterministic scene beats.
- `movie-project.js` builds an editable film timeline and a render manifest with format, codec, dimensions and required production stages.
- `tools/blender/render_movie_project.py` is an executable multi-scene procedural 3D animatic renderer. It creates a simple mannequin, location cues, basic blocking and a single H.264 MP4 timeline from Persian scene beats.
- `tests/movie-project.test.js` covers Persian scene splitting, basic action/location labels, timeline arithmetic and validation.

Current status: story/timeline planning plus a first procedural multi-scene animatic renderer. The renderer is not a photorealistic character generator or a modern text-to-video diffusion model. It does not yet provide realistic acting, lip-sync, generated dialogue, soundtrack, advanced editing or final cinematic quality. The renderer is run in CI as a low-resolution proof; a production GPU render service is not connected.

Run `npm test` with Node.js 20+. For the Blender preview, set `ARASH_MOVIE_SPEC` to a JSON object containing `story`, `durationSeconds`, `quality`, and `aspectRatio`, then run Blender with `tools/blender/render_movie_project.py`.
