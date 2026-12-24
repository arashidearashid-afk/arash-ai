# ARASH AI — Realistic Stylized 3D Character Design Brief

**Status:** Stage 1 — design specification locked; production mesh not yet approved.  
**Target style:** cinematic, realistic-stylized 3D animation (not photorealistic, not toy-like, not primitive-piece character).

## 1. Character identity

Create one original, reusable young-adult female animated character inspired by the user's supplied reference image. Preserve a recognizable design across every pose, shot and animation. The reference is the visual target for styling and outfit, not a request to reproduce a real person.

### Signature appearance
- Friendly, confident expression; warm natural skin shading with subtle blush.
- Large but anatomically integrated hazel/brown eyes, layered eyelids, shaped brows, natural nose bridge and nostrils, lips with a real mouth cavity and controllable smile.
- Dark chestnut brown bob haircut, voluminous layered curls, individually shaped clumps and fine strand breakup; no spherical hair beads.
- Yellow short-sleeve T-shirt, fitted blue denim jeans with waistband, seams, pockets and turned cuffs, dark belt with metal buckle, white sneakers with pink accents.
- Full-body proportions with a slightly stylized head-to-body ratio; natural shoulders, elbows, wrists, pelvis, knees, ankles, palms and fingers.

## 2. Proportion guide

Use total character height = 1.00 normalized unit for the design sheet. Keep a consistent human-like silhouette:
- Head: approximately 1/7.2 of total height (stylized, not oversized mascot head).
- Shoulder width: approximately 1.8 head widths.
- Torso (shoulder to pelvis): approximately 2.1 head heights.
- Legs: approximately 4.0 head heights from pelvis to floor.
- Hands reach approximately mid-thigh when relaxed.
- Feet are proportional to lower legs; avoid oversized shoe geometry.

These are initial art-direction targets. Validate the silhouette in front, side and three-quarter views before detailed sculpting.

## 3. Modeling requirements

### Body
- Build a continuous deformable body mesh with clean quad-based edge flow around shoulders, elbows, wrists, hips, knees, ankles and fingers.
- No visible disconnected primitive spheres/capsules for anatomy.
- Use smooth anatomical transitions and believable volume; keep the intended stylized proportions.
- Separate eyes, teeth, tongue, hair and clothing only where technically appropriate.

### Face
- Sculpt cheeks, jawline, chin, nose and ears as a coherent head.
- Create separate upper/lower eyelids and eye sockets; eyes must sit naturally in the face.
- Create a mouth cavity, lips, teeth and tongue suitable for speech shapes.
- Provide facial controls/blend shapes for blink, squint, brow raise, smile, frown, open mouth and phoneme groups.

### Hair
- Build a coherent bob base with layered sculpted locks and controlled silhouette.
- Add strand detail only after the large hair masses read correctly from front, side and back.
- Hair must deform or follow the head without intersecting the face and shoulders.

### Clothing and materials
- Shirt: yellow cotton knit, subtle fabric roughness and seams; natural folds at shoulders, waist and elbows.
- Jeans: blue denim with seam stitching, pockets, waistband, belt loops, cuffs and restrained fabric texture.
- Shoes: white fabric/leather with pink star accent, laces, sole and separate material zones.
- Skin: soft subsurface scattering; hair anisotropy/highlights; denim roughness; metal buckle metallic response.
- Avoid flat single-color materials and excessive plastic gloss.

## 4. Required design-sheet views

Before final production topology, produce:
1. Full-body front orthographic.
2. Full-body side orthographic.
3. Full-body back orthographic.
4. Three-quarter full-body beauty view.
5. Face close-up showing eye, nose, mouth and hair detail.
6. Neutral A-pose (arms slightly away from torso) for rigging.

All views must show the same character, proportions, hairstyle, outfit and material palette.

## 5. Technical acceptance gates

Do not call the character production-ready until:
- The silhouette reads correctly in front, side and three-quarter views.
- No primitive-piece anatomy is visible.
- Clothing is fitted to the body and has readable seams/folds.
- Face has functional eyelids and mouth geometry.
- Mesh deformation is tested at shoulders, elbows, hips and knees.
- A neutral pose and a simple walk cycle do not cause mesh collapse or clothing intersections.
- The same character identity is preserved in exported .blend and .glb files.

## 6. Production order

1. Block out a unified body and head silhouette; render the six design views.
2. Sculpt/refine anatomy and facial planes.
3. Create hair masses and clothing as fitted meshes.
4. Retopologize and create UVs/materials.
5. Rig body and face; weight-paint and test deformations.
6. Animate a short five-second test only after the model passes the visual gates.
7. Export GLB and integrate the persistent character asset into ARASH AI.

## 7. Current limitations and honesty rule

The existing Blender script creates a primitive-based placeholder assembled from UV spheres and capsules. It is not the target production character. Do not reuse its current body geometry as a finished model, and do not describe a successful render as proof of production-quality modeling. The next implementation task is a new unified body/head blockout and multi-view design render, replacing the placeholder workflow incrementally.
