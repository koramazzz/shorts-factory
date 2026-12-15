# Look test: curveball scene in Blender

Test scene for comparing 3D looks (not part of the video pipeline).

    blender -b -P blender/render.py -- stills out 100 0.5 2.5 4.7
    blender -b -P blender/render.py -- clip out 100 30

render.py prints the seconds each frame took. It renders with Cycles on the CPU by default;
to test a GPU, set Cycles to the GPU (OptiX on NVIDIA) in setup_render.
