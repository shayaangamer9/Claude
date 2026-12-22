# ZStudio: cloud 3D animation studio (work in progress)

Pipeline: story -> voices (Kokoro) -> lip-sync visemes + expressions -> Blender render (Rocketbox avatars on real HDRI streets) -> FFmpeg MP4.

Status (honest):
- Tested here on CPU: voices, viseme/expression curves, Blender stills with two characters on a real street photo.
- Not yet tested: full moving dialogue video, Colab GPU rendering, AI video shots.
- cloud_tests/: two notebooks to prove a cloud GPU / hosted API works (written, not run).

Licences: Rocketbox avatars MIT, Poly Haven HDRIs CC0, Kokoro Apache-2.0.
