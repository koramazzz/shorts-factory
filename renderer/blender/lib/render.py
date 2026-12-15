"""Cycles render settings: the look comes from the job (config/channel.json blender.render, the same
for every machine), the device from the machine rendering it (blender.worker)."""
import addon_utils
import bpy


class DeviceError(RuntimeError):
    pass


def use_device(scene, device: str, denoise_on_gpu: bool):
    """device: "CPU", or a Cycles GPU backend ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"). A missing
    GPU is an error, not a silent fall back to a CPU render that would take many hours."""
    c = scene.cycles
    if device == "CPU":
        c.device = "CPU"
        return
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = device
    prefs.refresh_devices()
    gpus = [d for d in prefs.devices if d.type == device]
    if not gpus:
        raise DeviceError(f"no {device} device found; found {[(d.name, d.type) for d in prefs.devices]}")
    for d in prefs.devices:
        d.use = d.type == device
    c.device = "GPU"
    c.denoising_use_gpu = denoise_on_gpu
    print("render devices:", ", ".join(d.name for d in gpus), flush=True)


def configure(scene, video: dict, look: dict, machine: dict):
    """video: width, height, fps; look: blender.render; machine: device, denoise_on_gpu,
    resolution_percentage, threads."""
    addon_utils.enable("cycles", default_set=True)
    r, c = scene.render, scene.cycles
    r.engine = "CYCLES"
    use_device(scene, machine["device"], machine["denoise_on_gpu"])
    c.samples = look["samples"]
    c.use_adaptive_sampling = True
    c.adaptive_threshold = look["adaptive_threshold"]
    c.use_denoising = True
    c.denoiser = look["denoiser"]
    b = look["bounces"]
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = (
        b["max"], b["diffuse"], b["glossy"], b["transmission"])
    c.caustics_reflective = c.caustics_refractive = False
    r.use_motion_blur = True
    r.motion_blur_shutter = look["motion_blur_shutter"]
    r.use_persistent_data = True
    r.threads_mode = "AUTO" if not machine["threads"] else "FIXED"
    if machine["threads"]:
        r.threads = machine["threads"]
    r.resolution_x, r.resolution_y = video["width"], video["height"]
    r.resolution_percentage = machine["resolution_percentage"]
    r.fps, r.fps_base = video["fps"], 1.0
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    v = scene.view_settings
    v.view_transform, v.look, v.exposure = look["view_transform"], look["look"], look["exposure"]
