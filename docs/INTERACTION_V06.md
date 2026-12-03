# Render Studio 0.6 — Interaction and material

- Default GUI and CLI backend: `reference` (Python). The native backends remain optional extensions; teacher approval for their use in assessment is not assumed.
- Default workspace: Inspect. Compare shows the same pose and material for all modes, and an amplified difference map.
- Click and drag inside any viewport to rotate a virtual trackball in screen coordinates. Shift-drag horizontally to roll; mouse wheel to zoom; Home resets. Hover does not rotate. Orientation is a rotation matrix; Euler angles in the sidebar are informational only.
- The material selector changes the diffuse/ambient RGB coefficient in Lambert, Gouraud, Phong and Blinn-Phong, preserving white specular light. Wireframe remains cyan for legibility. Choose any color or reset to original. Custom colors switch to the Python backend because the current native ABI assumes the original base color. Select native again after resetting the material.
- Animation and GIF remain 120 frames, 5 seconds at nominal 24 FPS. Orientation is composed with the original three-axis animation.
- Local verification: 24 passed, 1 skipped (CUDA), 15 subtests passed with C++ compiled on Linux; workspace smoke test passed in Xvfb. Windows and macOS not verified for this version.
