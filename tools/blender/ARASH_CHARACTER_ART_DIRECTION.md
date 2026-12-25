# ARASH Character Visual Target — Reference Lock

The two user-provided reference sheets define the required visual direction.

## Target identity
Create one reusable young-adult female stylized character, with:
- warm friendly expression and lively large brown eyes with layered iris, pupil, eyelids and multiple catchlights;
- softly shaped cheeks, a readable nose bridge and tip, expressive lips and a real mouth cavity;
- voluminous chestnut-brown layered hair with individually shaped clumps/locks, fringe and highlights;
- coherent human anatomy and silhouette: shoulders, rib cage, waist, pelvis, elbows, wrists, palms, five articulated fingers per hand, knees, ankles and feet;
- yellow short-sleeve T-shirt, blue high-waisted jeans with seams and cuffs, white sneakers with pink accents;
- polished, appealing proportions close to the left 3D-cartoon reference, not a primitive mannequin.

## Three output looks from the same character design
1. CARTOON_3D: rounded appealing forms, rich warm colors, soft cinematic lighting and detailed 3D materials.
2. ANIMATION_3D: dimensional feature-animation look, refined anatomy and facial acting, fabric/hair shading, cinematic camera and lighting.
3. ANIME_2D: clean linework, cel-shaded materials, anime eye treatment and controlled 2D-style highlights.

These are style outputs of one character identity, not three unrelated characters.

## Non-negotiable modelling requirements
- Do not build the visible body from disconnected spheres, capsules or primitive blocks.
- Head, neck, torso and limbs must have deliberately modelled organic silhouettes and clean topology.
- Use deformation-ready meshes with meaningful vertex weights; rigid bone-parenting is not an acceptable substitute for body skinning.
- Add eyelid/blink controls, jaw opening, lip shapes/visemes, brows, cheeks and eye aim.
- Each hand needs a palm and five separately articulated fingers with multiple segments.
- Hair must read as designed layered locks, not a single helmet/cap with a few tubes.
- Clothing must follow the body silhouette and have visible seams, cuffs and believable folds.
- Validate with front, side and three-quarter turntables plus neutral, smile, blink, talking and walk poses before producing a cinematic shot.

## Acceptance gate
Do not label the character production-ready or advertise a studio-quality result until:
- turntable silhouette is coherent from front/side/three-quarter;
- no visible gaps or detached body parts;
- weighted deformation passes shoulder, elbow, wrist, hip and knee tests;
- face can blink, smile, frown and speak;
- hands visibly articulate;
- a short walk and a dialogue test render without obvious intersections or mannequin stiffness.

## Current implementation status
The existing procedural V2 character remains a prototype. It uses lofts and ellipsoids, with rigid bone attachment for many parts; it does not yet satisfy the continuous organic topology and weighted-skin requirements above. The facial/finger control script adds control bones but does not solve those missing modelling and skinning requirements.


## Uploaded visual reference requirements (2026-12-25)

Treat the uploaded two-image reference set as the visual acceptance target, not merely loose inspiration.

### Reference A — same girl across 3D cartoon and anime
- Left panel: polished feature-animation 3D girl; softly rounded but believable face, large glossy brown eyes, distinct upper/lower eyelids, expressive eyebrows, visible nose and open smiling mouth with teeth; voluminous wavy chestnut bob with separated locks and flyaways.
- Right panel: anime interpretation of the same core identity; clean confident linework, large layered eyes with highlights, deliberate hair strands/fringe, readable nose and mouth, expressive pose.
- Shared signature outfit: bright yellow T-shirt, blue cuffed jeans, white sneakers with pink star/accent details, simple earrings. Preserve this as the default identity outfit.

### Reference B — three deliberate style treatments
- CARTOON: playful, rounded, high-expression character design with rich materials and readable silhouette.
- FEATURE ANIMATION: polished dimensional 3D character with soft skin shading, detailed hair, fitted fabric, expressive pose and cinematic environment.
- ANIME: intentional 2D anime design with clean line art, cel shading, designed hair shapes and expressive eyes.
- The three panels must read as designed style adaptations, not as random unrelated generator outputs. Maintain recognizable identity cues (hair color, eye color, face shape and overall silhouette), while allowing style-appropriate proportions and clothing variants.

### Hard visual rejection criteria
Reject a render automatically or mark it failed for human review if:
- eyes, eyebrows, nose, mouth, ears, hair, hands, feet or shoes are missing or visually detached;
- hair exposes a bald scalp when the head turns, tilts or bends;
- feet point backward, legs twist, knees bend in the wrong direction, or shoes face the wrong way;
- the face is blank, eyes are painted-on dots, or mouth is a flat mark;
- the character is tiny in frame, frozen in a T-pose/idle mannequin stance, or obscured by scenery;
- the result resembles a generic MakeHuman mannequin, primitive tree/shape assembly or untextured game placeholder.

### Required review renders before a long animation
Produce a contact sheet with front, side, three-quarter, back, close-up face, head tilted down, head turned left/right, both feet planted, walk contact pose, and walk passing pose. Include a second sheet for neutral, smile, blink, surprised, sad and talking expressions. A human visual review must approve these before any long cinematic render starts.
