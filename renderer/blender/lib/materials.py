"""Procedural materials shared by every sport kit: mown grass, infield clay, chalk, plain surfaces,
ball leather with its seam groove, stitching thread, stadium seating and floodlight panes.
Colours are linear RGB; LOOK holds every material's look constants, and a kit can change any of
them for its own copy of a material (grass(stripeM=4.572) for a football field's 5-yard stripes)."""
from .nodes import material

LOOK = {
    "grass": {"dark": (0.010, 0.040, 0.006), "light": (0.028, 0.080, 0.010), "stripeM": 3.05,
              "stripeGain": 0.22, "patchScale": 0.35, "tuftScale": 70.0, "bladeScale": 260.0,
              "tuftDark": (0.62, 0.66, 0.6), "tuftLight": (1.25, 1.3, 1.15), "bump": 0.7, "bumpM": 0.008,
              "rough": 0.8},
    "clay": {"base": (0.20, 0.085, 0.040), "dry": (0.34, 0.18, 0.095), "wet": (0.11, 0.045, 0.022),
             "toneScale": 2.5, "grainScale": 160.0, "pebbleScale": 220.0, "pebbleSize": 0.12,
             "pebble": (0.42, 0.33, 0.24), "clodScale": 35.0, "bump": 0.8, "bumpM": 0.006, "rough": 0.93},
    "chalk": {"color": (0.80, 0.80, 0.77), "dirt": (0.30, 0.17, 0.10), "grainScale": 300.0, "scuffScale": 40.0, "rough": 0.9},
    "rubber": {"color": (0.78, 0.78, 0.76), "rough": 0.55},
    "leather": {"white": (0.80, 0.77, 0.69), "scuff": (0.60, 0.55, 0.46), "groove": (0.42, 0.36, 0.30),
                "grooveM": 0.0011, "grainScale": 5200.0, "scuffScale": 160.0, "rough": 0.42},
    "thread": {"color": (0.55, 0.020, 0.018), "rough": 0.62},
    "padding": {"color": (0.020, 0.024, 0.028), "rough": 0.7},
    "stands": {"color": (0.09, 0.095, 0.10), "rowM": 0.85, "rough": 0.85},
    # a full house seen from the field: one blob of clothing per seat, in ordinary mixed colours
    "crowd": {"seatM": 0.5, "scatter": 0.7, "rough": 0.9, "gap": (0.03, 0.03, 0.035), "blob": (0.30, 0.52),
              "clothes": [(0.50, 0.49, 0.46), (0.06, 0.07, 0.10), (0.24, 0.21, 0.17), (0.10, 0.17, 0.27), (0.36, 0.11, 0.08),
                          (0.02, 0.022, 0.028), (0.62, 0.60, 0.56), (0.16, 0.16, 0.17)]},
    "bank": {"color": (0.055, 0.095, 0.045), "rough": 0.95},        # far, plain ground out to the horizon
    "glass": {"color": (0.01, 0.012, 0.015), "rough": 0.08},
    "lamps": {"color": (1.0, 0.95, 0.86), "strength": 60.0, "paneM": (0.7, 0.6)},
    "arcRadiusM": 45.0,
}


def grass(**changes):
    L = {**LOOK["grass"], **changes}

    def build(g):
        co = g.coords()
        base = g.mix((g.noise(co, L["patchScale"], 4), "Factor"), L["dark"] + (1,), L["light"] + (1,))
        # mowing stripes: alternate bands across the field, brighter / darker by stripeGain
        across = g.node("ShaderNodeSeparateXYZ", {"Vector": co})
        band = g.math("SINE", (g.math("MULTIPLY", (across, "X"), 3.14159 / L["stripeM"]), 0))
        shade = g.math("MULTIPLY_ADD", (g.math("SIGN", (band, 0)), 0), L["stripeGain"] * 0.5)
        shade.inputs[2].default_value = 1.0
        col = g.multiply(base, (g.node("ShaderNodeCombineColor", {"Red": (shade, 0), "Green": (shade, 0), "Blue": (shade, 0)}), 0))
        # tufts (voronoi cells) and blades (fine noise), each lightening or darkening the green
        tufts = g.node("ShaderNodeTexVoronoi", {"Vector": co, "Scale": L["tuftScale"]})
        blades = g.noise(co, L["bladeScale"], 4, 0.7)
        col = g.multiply(col, (g.ramp((tufts, "Distance"), [(0.0, L["tuftDark"]), (0.7, L["tuftLight"])]), 0))
        col = g.multiply(col, (g.ramp((blades, "Factor"), [(0.3, L["tuftDark"]), (0.7, L["tuftLight"])]), 0))
        height = g.math("ADD", (tufts, "Distance"), (blades, "Factor"))
        bump = g.bump((height, 0), L["bump"], L["bumpM"])
        return g.principled(Base_Color=col, Roughness=L["rough"], Normal=(bump, "Normal"))

    return material("grass", build)


def clay():
    L = LOOK["clay"]

    def build(g):
        co = g.coords()
        tone = g.noise(co, L["toneScale"], 6, 0.6)
        col = (g.ramp((tone, "Factor"), [(0.3, L["wet"]), (0.5, L["base"]), (0.75, L["dry"])]), 0)
        grain = g.noise(co, L["grainScale"], 8, 0.7)
        col = g.multiply(col, (g.ramp((grain, "Factor"), [(0.3, (0.6, 0.6, 0.6)), (0.75, (1.25, 1.2, 1.15))]), 0))
        # pebbles and clods: small voronoi cells, lighter at their centres
        pebbles = g.node("ShaderNodeTexVoronoi", {"Vector": co, "Scale": L["pebbleScale"]})
        col = g.mix((g.math("LESS_THAN", (pebbles, "Distance"), L["pebbleSize"]), 0), col, L["pebble"] + (1,))
        clods = g.node("ShaderNodeTexVoronoi", {"Vector": co, "Scale": L["clodScale"]})
        height = g.math("ADD", (clods, "Distance"), (g.math("MULTIPLY", (grain, "Factor"), 1.5), 0))
        height = g.math("SUBTRACT", (height, 0), (g.math("MULTIPLY", (pebbles, "Distance"), -0.5), 0))
        bump = g.bump((height, 0), L["bump"], L["bumpM"])
        return g.principled(Base_Color=col, Roughness=L["rough"], Normal=(bump, "Normal"))

    return material("clay", build)


def chalk(**changes):
    """Chalk with grain and scuffs where the clay shows through."""
    L = {**LOOK["chalk"], **changes}

    def build(g):
        co = g.coords()
        grain = g.noise(co, L["grainScale"], 6)
        col = g.mix((grain, "Factor"), (L["color"][0] * 0.8, L["color"][1] * 0.78, L["color"][2] * 0.72, 1), L["color"] + (1,))
        scuff = g.noise(co, L["scuffScale"], 8, 0.7)
        return g.principled(Base_Color=g.mix((g.ramp((scuff, "Factor"), [(0.3, (1, 1, 1)), (0.42, (0, 0, 0))]), 0), col, L["dirt"] + (1,)),
                            Roughness=L["rough"])

    return material("chalk", build)


def plain(name, key):
    L = LOOK[key]
    return material(name, lambda g: g.principled(Base_Color=L["color"] + (1,), Roughness=L["rough"]))


def leather(**changes):
    """Ball leather; the mesh carries a 'seam' attribute: metres from the seam's centre line."""
    L = {**LOOK["leather"], **changes}

    def build(g):
        co = g.coords()
        seam = g.node("ShaderNodeAttribute", attribute_name="seam")
        groove = g.node("ShaderNodeMapRange", {"Value": (seam, "Factor"), "From Min": 0.0, "From Max": L["grooveM"],
                                               "To Min": 0.0, "To Max": 1.0})
        scuff = g.noise(co, L["scuffScale"], 6)
        scuffed = g.ramp((scuff, "Factor"), [(0.55, L["white"]), (0.8, L["scuff"])])
        col = g.mix((groove, 0), L["groove"] + (1,), (scuffed, 0))
        grain = g.noise(co, L["grainScale"], 3, 0.6)
        height = g.math("ADD", (g.math("MULTIPLY", (groove, 0), 1.0), 0), (g.math("MULTIPLY", (grain, "Factor"), 0.08), 0))
        bump = g.bump((height, 0), 0.6, 0.0004)
        return g.principled(Base_Color=col, Roughness=L["rough"], Normal=(bump, "Normal"),
                            Sheen_Weight=0.15)

    return material("leather", build)


def stands():
    L = LOOK["stands"]

    def build(g):
        rows = g.node("ShaderNodeTexWave", {"Vector": g.coords(), "Scale": 1.0 / L["rowM"]},
                      wave_type="BANDS", bands_direction="Z")
        col = g.mix((rows, "Factor"), (L["color"][0] * 0.4, L["color"][1] * 0.4, L["color"][2] * 0.4, 1), L["color"] + (1,))
        return g.principled(Base_Color=col, Roughness=L["rough"])

    return material("stands", build)


def crowd():
    """The people in the seats: a cell of its own clothes per person, dark between them."""
    L = LOOK["crowd"]

    def build(g):
        seat = g.node("ShaderNodeTexVoronoi", {"Vector": g.coords(), "Scale": 1.0 / L["seatM"], "Randomness": L["scatter"]})
        who = g.node("ShaderNodeSeparateColor", {"Color": (seat, "Color")})
        clothes = g.ramp((who, "Red"), [(i / len(L["clothes"]), c) for i, c in enumerate(L["clothes"])])
        clothes.color_ramp.interpolation = "CONSTANT"
        person = g.ramp((seat, "Distance"), [(L["blob"][0], (1.0, 1.0, 1.0)), (L["blob"][1], (0.0, 0.0, 0.0))])
        return g.principled(Base_Color=g.mix((person, 0), L["gap"] + (1,), (clothes, 0)), Roughness=L["rough"])

    return material("crowd", build)


def _windows(name, lit, dim, strength, pane, mortar):
    """A grid of glowing panes (suite windows, floodlight lamps) with dark frames between, laid
    round the stadium's arc: across = angle round the plate (as metres at radius), up = height."""
    def build(g):
        xyz = g.node("ShaderNodeSeparateXYZ", {"Vector": g.coords()})
        around = g.math("MULTIPLY", (g.math("ARCTAN2", (xyz, "X"), (xyz, "Y")), 0), LOOK["arcRadiusM"])
        uv = g.node("ShaderNodeCombineXYZ", {"X": (around, 0), "Y": (xyz, "Z")})
        grid = g.node("ShaderNodeTexBrick", {"Vector": (uv, "Vector"), "Scale": 1.0, "Color1": lit + (1,),
                                             "Color2": dim + (1,), "Mortar": (0, 0, 0, 1), "Mortar Size": mortar,
                                             "Brick Width": pane[0], "Row Height": pane[1]})
        return g.node("ShaderNodeEmission", {"Color": (grid, "Color"), "Strength": strength})

    return material(name, build)


def lamps():
    L = LOOK["lamps"]
    return _windows("lamps", L["color"], L["color"], L["strength"], L["paneM"], 0.4)
