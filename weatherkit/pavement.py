from .graph import pigment


def pavement_details(g, position, uv, age, seed):
    m = g.math
    plane = g.vec("MULTIPLY", position, (1, 1, 0))
    offset = g.vec("SCALE", (0.137, 0.263, 0), seed)
    plane = g.vec("ADD", plane, offset)
    x, y = (g.separate(uv, axis) for axis in "XY")
    edge = m("MINIMUM", x, m("SUBTRACT", 1, x))
    shoulders = g.ramp(edge, 0.015, 0.17, 1, 0, "Drainage and curb strip")
    wheel = g.ramp(m("ABSOLUTE", m("SUBTRACT", edge, 0.237)), 0.025, 0.115, 1, 0)

    # Use object units for the fracture network even on long UV-mapped roads.
    jagged = g.warp(g.warp(plane, 3.9, 0.115, "Road block displacement"), 17, 0.018, "Broken crack edge")
    fatigue = g.cells(jagged, 5.9, "DISTANCE_TO_EDGE", "Fatigue fractures")
    slab = g.cells(g.warp(plane, 1.1, 0.22, "Uneven transverse cracks"), 1.55, "DISTANCE_TO_EDGE")
    distressed = g.ramp(g.noise(plane, 1.45, 2, "Isolated structural failure"), 0.39, 0.71, 0.015, 1)
    width = g.ramp(age, 0.1, 1, 0.013, 0.062)
    mesh_crack = m(
        "MULTIPLY",
        g.ramp(fatigue, 0.002, width, 1, 0),
        m("MULTIPLY", distressed, m("MAXIMUM", .24, m("MAXIMUM", wheel, shoulders))),
    )
    transverse = m(
        "MULTIPLY",
        g.ramp(slab, 0.001, m("MULTIPLY", width, 0.51), 1, 0),
        g.ramp(g.noise(jagged, 4.8, 1), 0.33, 0.68, 0.17, 1),
    )
    curve = m("ADD", 0.243, m("MULTIPLY", g.noise(g.combine(y=y), 6.5, 2, "Broken wheel-path seam"), 0.043))
    trail = m("ABSOLUTE", m("SUBTRACT", edge, curve))
    longitudinal = m(
        "MULTIPLY",
        g.ramp(trail, 0.0007, 0.0041, 1, 0),
        g.ramp(g.noise(jagged, 2.25, 2), 0.42, 0.68, 0.04, 0.85),
    )
    crack = m("MAXIMUM", mesh_crack, m("MAXIMUM", transverse, longitudinal))

    # A saw-cut repair has a straighter boundary than spreading moisture.
    offset = g.vec("SUBTRACT", uv, (0.635, 0.615, 0))
    patch_x = m("ABSOLUTE", m("ADD", g.separate(offset, "X"), m("MULTIPLY", g.separate(offset, "Y"), -0.14)))
    patch_y = m("ABSOLUTE", g.separate(offset, "Y"))
    patch_d = m("MAXIMUM", m("DIVIDE", patch_x, 0.126), m("DIVIDE", patch_y, 0.076))
    chip = g.ramp(g.noise(plane, 39, 2, "Raveled repair border"), 0.38, 0.64, -0.024, 0.033)
    patch_d = m("ADD", patch_d, chip)
    repair = g.ramp(patch_d, 0.962, 1.022, 1, 0, "Saw-cut bituminous repair")
    seam = g.ramp(m("ABSOLUTE", m("SUBTRACT", patch_d, 1.013)), 0.005, 0.040, 1, 0)
    crack = m("MULTIPLY", crack, m("SUBTRACT", 1, m("MULTIPLY", repair, 0.93)))

    grit = g.warp(plane, 48, 0.006, "Loose and partially embedded aggregate")
    coarse = g.ramp(g.cells(grit, 92), 0.048, 0.36, 0.96, 0)
    small = g.ramp(g.cells(grit, 176), 0.04, 0.33, 0.54, 0)
    aggregate = m("MAXIMUM", coarse, small)
    ravel = m(
        "MULTIPLY",
        m("MAXIMUM", m("MULTIPLY", shoulders, 0.88), m("MULTIPLY", wheel, 0.55)),
        g.ramp(g.noise(plane, 4.3, 2), 0.28, 0.74, 0.18, 1),
    )
    stone_color = g.color("MIX", aggregate, pigment("5c5851"), pigment("a3a09a"))
    return crack, repair, seam, aggregate, stone_color, ravel
