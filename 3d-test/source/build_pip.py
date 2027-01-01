# Pip 3D starter model. Run inside Blender (Scripting > Python Console):
#   exec(open(r"C:\Users\Tony_\Documents\Pip3D\build_pip.py", encoding="utf-8").read())
# Builds Pip from simple shapes, adds idle + sleep animations, exports pip.glb, saves pip.blend, renders preview PNGs.
import bpy, math, os, traceback
from mathutils import Vector

OUT = r"C:\Users\Tony_\Documents\Pip3D"
LOG = os.path.join(OUT, "log.txt")
_lines = []
def log(*a):
    _lines.append(" ".join(str(x) for x in a))
    try:
        with open(LOG, "w", encoding="utf-8") as f: f.write("\n".join(_lines))
    except Exception: pass

def main():
    log("Blender", bpy.app.version_string)
    # ---- clean scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.actions, bpy.data.cameras):
        for b in list(blk): blk.remove(b)

    # ---- materials (names matter: the web page swaps colours by name)
    mats = {}
    def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    def mat(name, rgb, rough=0.75):
        # rgb is written as normal screen (sRGB) colour; Blender wants linear values
        rgb = tuple(lin(c) for c in rgb)
        m = bpy.data.materials.new(name); m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*rgb, 1)
            bsdf.inputs["Roughness"].default_value = rough
        m.diffuse_color = (*rgb, 1)
        mats[name] = m; return m
    mat("fur",        (0.94, 0.54, 0.26))
    mat("fur_light",  (0.99, 0.94, 0.86))
    mat("fur_dark",   (0.25, 0.16, 0.12))
    mat("ear_inner",  (0.96, 0.76, 0.68))
    mat("eye",        (0.10, 0.06, 0.05), 0.3)
    mat("shine",      (1, 1, 1), 0.2)
    mat("blush",      (1.0, 0.55, 0.52))
    mat("gold",       (1.0, 0.79, 0.29), 0.35)
    mat("beanie",     (0.30, 0.55, 0.41))
    mat("glass_frame",(0.25, 0.16, 0.12), 0.4)

    # ---- helpers
    def smooth(o):
        for p in o.data.polygons: p.use_smooth = True
    def empty(name, world, parent=None):
        e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
        e.empty_display_type = 'PLAIN_AXES'; e.empty_display_size = 0.1
        e.parent = parent
        e.location = Vector(world) - (parent.matrix_world.translation if parent else Vector((0,0,0)))
        bpy.context.view_layer.update(); return e
    def sphere(name, m, world, scale, parent=None, rot=(0,0,0)):
        small = max(scale) < 0.13
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12 if small else 20, ring_count=8 if small else 12, radius=1)
        o = bpy.context.active_object; o.name = name; o.data.name = name
        o.data.materials.append(mats[m]); smooth(o)
        o.parent = parent
        o.location = Vector(world) - (parent.matrix_world.translation if parent else Vector((0,0,0)))
        o.scale = scale; o.rotation_euler = rot
        bpy.context.view_layer.update(); return o
    def cone(name, m, world, r, depth, parent=None, rot=(0,0,0), verts=16, scale=(1,1,1)):
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=0, depth=depth)
        o = bpy.context.active_object; o.name = name; o.data.name = name
        o.data.materials.append(mats[m]); smooth(o)
        o.parent = parent
        o.location = Vector(world) - (parent.matrix_world.translation if parent else Vector((0,0,0)))
        o.rotation_euler = rot; o.scale = scale
        bpy.context.view_layer.update(); return o

    # ---- rig of empties (face looks toward -Y)
    root = empty("Pip", (0,0,0))
    head = empty("Head", (0,0,1.2), root)
    tailP = empty("TailPivot", (0.12,0.30,0.22), root)
    earLP = empty("EarL_Pivot", (-0.40,0.02,1.55), head)
    earRP = empty("EarR_Pivot", ( 0.40,0.02,1.55), head)
    earLP.rotation_euler = (0, -0.28, 0); earRP.rotation_euler = (0, 0.28, 0)

    # ---- body (rounder, softer, visible legs)
    body = sphere("Body", "fur", (0,0,0.66), (0.38,0.33,0.44), root)
    sphere("Belly", "fur_light", (0,-0.21,0.62), (0.27,0.17,0.34), root)
    sphere("Leg_L", "fur", (-0.15,-0.04,0.27), (0.13,0.13,0.20), root)
    sphere("Leg_R", "fur", ( 0.15,-0.04,0.27), (0.13,0.13,0.20), root)
    armL = sphere("Arm_L", "fur", (-0.34,-0.10,0.70), (0.08,0.08,0.20), root, (0,0.12,0))
    armR = sphere("Arm_R", "fur", ( 0.34,-0.10,0.70), (0.08,0.08,0.20), root, (0,-0.12,0))
    sphere("Paw_L", "fur_dark", (-0.36,-0.10,0.53), (0.09,0.09,0.08), root)
    sphere("Paw_R", "fur_dark", ( 0.36,-0.10,0.53), (0.09,0.09,0.08), root)
    sphere("Foot_L", "fur_dark", (-0.15,-0.10,0.09), (0.13,0.17,0.08), root)
    sphere("Foot_R", "fur_dark", ( 0.15,-0.10,0.09), (0.13,0.17,0.08), root)

    # ---- merge torso + arms + legs into ONE smooth mesh (keeps the name "Body" so the idle breathing still works)
    try:
        parts = [bpy.data.objects[n] for n in ("Leg_L","Leg_R")]
        bpy.ops.object.select_all(action='DESELECT')
        for o in parts + [body]: o.select_set(True)
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.join()
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        body.data.name = "Body"
        body.data.remesh_voxel_size = 0.03
        bpy.ops.object.voxel_remesh()
        sm = body.modifiers.new("sm", "SMOOTH"); sm.factor = 0.9; sm.iterations = 8
        bpy.ops.object.modifier_apply(modifier="sm")
        dc = body.modifiers.new("dc", "DECIMATE"); dc.ratio = 0.3
        bpy.ops.object.modifier_apply(modifier="dc")
        smooth(body)
        log("body merged:", len(body.data.polygons), "faces")
    except Exception:
        log("merge failed:\n" + traceback.format_exc())

    # ---- head (flatter and wider; cheeks blend into the muzzle)
    sphere("HeadMesh", "fur", (0,0,1.20), (0.72,0.52,0.44), head)
    sphere("Muzzle", "fur_light", (0,-0.38,1.05), (0.40,0.21,0.17), head)
    sphere("CheekFluff_L", "fur_light", (-0.46,-0.18,1.07), (0.26,0.20,0.16), head)
    sphere("CheekFluff_R", "fur_light", ( 0.46,-0.18,1.07), (0.26,0.20,0.16), head)
    for side, sx in (("L",-1),("R",1)):
        for k,(z,tilt) in enumerate(((1.00,0.6),(1.08,0.3),(1.16,0.0))):
            th = sx*(math.pi/2 + tilt)
            bx = 0.60 - 0.02*k
            d = Vector((math.sin(th), 0, math.cos(th)))
            c = Vector((sx*bx, -0.13, z)) + d*0.07
            cone(f"Tuft_{side}{k}", "fur_light", (c.x, c.y, c.z), 0.115, 0.21, head, (0, th, 0), verts=14, scale=(1,0.7,1))
    sphere("Nose", "fur_dark", (0,-0.55,1.13), (0.065,0.05,0.05), head)
    sphere("Blush_L", "blush", (-0.42,-0.42,1.09), (0.09,0.025,0.06), head, (0,0,0.3))
    sphere("Blush_R", "blush", ( 0.42,-0.42,1.09), (0.09,0.025,0.06), head, (0,0,-0.3))
    eyeL = sphere("Eye_L", "eye", (-0.26,-0.47,1.23), (0.115,0.06,0.125), head)
    eyeR = sphere("Eye_R", "eye", ( 0.26,-0.47,1.23), (0.115,0.06,0.125), head)
    sphere("EyeShine_L", "shine", (-0.285,-0.522,1.275), (0.036,0.018,0.036), head)
    sphere("EyeShine_R", "shine", ( 0.235,-0.522,1.275), (0.036,0.018,0.036), head)
    sphere("Brow_L", "fur_light", (-0.26,-0.43,1.39), (0.075,0.03,0.022), head, (0,0,0.12))
    sphere("Brow_R", "fur_light", ( 0.26,-0.43,1.39), (0.075,0.03,0.022), head, (0,0,-0.12))
    # ears: three nested layers give a smooth dark rim, orange face and pink inside
    for s, sx, piv in (("L",-1,earLP),("R",1,earRP)):
        ex_ = sx*0.44
        cone(f"Ear_{s}", "fur", (ex_,-0.02,1.74), 0.22, 0.46, piv, scale=(1,0.5,1), verts=24)
        cone(f"EarRim_{s}", "fur_dark", (ex_,0.02,1.77), 0.27, 0.52, piv, scale=(1,0.5,1), verts=24)
        cone(f"EarInner_{s}", "ear_inner", (ex_,-0.105,1.69), 0.14, 0.32, piv, scale=(1,0.4,1), verts=24)

    # ---- tail: one smooth bushy mesh, curled to the side, cream tip with a zigzag edge (two materials on one surface)
    T = -0.70
    ax = Vector((0, math.sin(-T), math.cos(T)))
    tc = Vector((0.14,0.54,0.58))
    tail = sphere("Tail", "fur", (tc.x,tc.y,tc.z), (0.30,0.30,0.66), tailP, (T,0,0))
    try:
        import bmesh
        bpy.ops.object.select_all(action='DESELECT'); tail.select_set(True)
        bpy.context.view_layer.objects.active = tail
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        tail.data.remesh_voxel_size = 0.04
        bpy.ops.object.voxel_remesh()
        CURL = 0.30
        bm = bmesh.new(); bm.from_mesh(tail.data)
        for v in bm.verts:
            k = (v.co.dot(ax) + 0.66) / 1.32
            v.co.x += CURL * k * k
        bm.to_mesh(tail.data); bm.free()
        sm = tail.modifiers.new("sm", "SMOOTH"); sm.factor = 0.8; sm.iterations = 4
        bpy.ops.object.modifier_apply(modifier="sm")
        exv = Vector((1,0,0)); eyv = Vector((0, ax.z, -ax.y))
        def zig_thresh(c):
            t = c.dot(ax); k = (t + 0.66) / 1.32
            cx = c.x - CURL * k * k
            ang = math.atan2(c.dot(eyv), cx)
            zig = abs(((ang / math.tau) * 5.0) % 1.0 - 0.5) * 2.0
            return t, 0.10 + 0.22 * zig
        # smooth per-vertex mask (0 = orange fur, 1 = cream tip); the web viewer turns it into a clean zigzag edge
        mask = tail.data.color_attributes.new("mask", "FLOAT_COLOR", "POINT")
        for i, v in enumerate(tail.data.vertices):
            t, th = zig_thresh(v.co)
            d = max(0.0, min(1.0, 0.5 + (t - th) / 0.10))
            mask.data[i].color = (d, d, d, 1.0)
        tail.data.color_attributes.active_color = mask
        smooth(tail)
        log("tail built:", len(tail.data.polygons), "faces")
    except Exception:
        log("tail failed:\n" + traceback.format_exc())

    # ---- accessories (each is ONE joined object; hidden in renders, the web page toggles them by name)
    bpy.context.view_layer.update()
    def acc_obj(name, m, world, scale=(1,1,1), rot=(0,0,0)):
        o = bpy.context.active_object; o.name = name; o.data.name = name
        o.data.materials.append(mats[m]); smooth(o)
        o.parent = head; o.location = Vector(world) - head.matrix_world.translation
        o.rotation_euler = rot; o.scale = scale
        bpy.context.view_layer.update(); return o
    def join(objs, name):
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        j = objs[0]; j.name = name; j.data.name = name; return j
    # crown: gold band with five points
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.20, depth=0.10)
    parts = [acc_obj("c_band", "gold", (0,0,1.66), (1,0.85,1))]
    for k in range(5):
        a_ = k * math.tau / 5
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.06, radius2=0, depth=0.17)
        parts.append(acc_obj(f"c_pt{k}", "gold", (0.19*math.cos(a_), 0.16*math.sin(a_), 1.795)))
    crown = join(parts, "hat_crown")
    # beanie: dome, cuff and pom (ears poke out the top)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1)
    parts = [acc_obj("b_dome", "beanie", (0,0,1.62), (0.50,0.42,0.28))]
    bpy.ops.mesh.primitive_torus_add(major_radius=0.50, minor_radius=0.05, major_segments=32, minor_segments=10)
    parts.append(acc_obj("b_cuff", "beanie", (0,0,1.52), (1,0.76,1)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=0.11)
    parts.append(acc_obj("b_pom", "fur_light", (0,0,1.96)))
    beanie = join(parts, "hat_beanie")
    # glasses: two rings, a bridge and two temples
    bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.02, major_segments=32, minor_segments=8)
    parts = [acc_obj("g_L", "glass_frame", (-0.26,-0.53,1.23), rot=(math.pi/2,0,0))]
    bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.02, major_segments=32, minor_segments=8)
    parts.append(acc_obj("g_R", "glass_frame", (0.26,-0.53,1.23), rot=(math.pi/2,0,0)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.014, depth=0.22)
    parts.append(acc_obj("g_bridge", "glass_frame", (0,-0.535,1.25), rot=(0,math.pi/2,0)))
    for sx in (-1,1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.014, depth=0.36)
        parts.append(acc_obj(f"g_temple{sx}", "glass_frame", (sx*0.41,-0.36,1.24), rot=(math.pi/2,0,0)))
    glasses = join(parts, "glasses_round_L")
    bpy.context.view_layer.update()
    acc = [crown, beanie, glasses]
    for a in acc: a.hide_render = True; a.hide_viewport = True
    log("model built,", len(bpy.data.objects), "objects")

    # ---- animations (one NLA track per clip, so the glTF has clips named idle and sleep)
    scene = bpy.context.scene
    scene.render.fps = 24
    def rest(o): return {"location": tuple(o.location), "rotation_euler": tuple(o.rotation_euler), "scale": tuple(o.scale)}
    RESTS = {o.name: rest(o) for o in bpy.data.objects}
    def add_clip(clip, spec):
        for name, chans in spec.items():
            o = bpy.data.objects[name]
            ad = o.animation_data_create()
            act = bpy.data.actions.new(f"{clip}_{name}")
            ad.action = act
            for prop, keys in chans.items():
                for f, val in keys:
                    setattr(o, prop, val); o.keyframe_insert(prop, frame=f)
            for prop, val in RESTS[name].items(): setattr(o, prop, val)
            tr = ad.nla_tracks.new(); tr.name = clip
            st = tr.strips.new(clip, 1, act); st.name = clip
            try:
                if hasattr(st, "action_slot") and getattr(act, "slots", None) and len(act.slots): st.action_slot = act.slots[0]
            except Exception as e: log("slot note:", e)
            ad.action = None
    def S(n, k): s = RESTS[n]["scale"]; return (s[0]*k[0], s[1]*k[1], s[2]*k[2])
    def R(n, x=0, y=0, z=0): r = RESTS[n]["rotation_euler"]; return (r[0]+x, r[1]+y, r[2]+z)
    add_clip("idle", {
        "Body":       {"scale": [(1,S("Body",(1,1,1))),(25,S("Body",(1.02,1.02,1.04))),(49,S("Body",(1,1,1)))]},
        "Head":       {"rotation_euler": [(1,R("Head")),(25,R("Head",0.03,0,0.02)),(49,R("Head"))]},
        "TailPivot":  {"rotation_euler": [(1,R("TailPivot",0,0,-0.2)),(25,R("TailPivot",0,0,0.2)),(49,R("TailPivot",0,0,-0.2))]},
        "EarL_Pivot": {"rotation_euler": [(1,R("EarL_Pivot")),(30,R("EarL_Pivot")),(33,R("EarL_Pivot",0.3)),(36,R("EarL_Pivot")),(49,R("EarL_Pivot"))]},
        "Eye_L":      {"scale": [(1,S("Eye_L",(1,1,1))),(28,S("Eye_L",(1,1,1))),(31,S("Eye_L",(1,1,0.1))),(34,S("Eye_L",(1,1,1))),(49,S("Eye_L",(1,1,1)))]},
        "Eye_R":      {"scale": [(1,S("Eye_R",(1,1,1))),(28,S("Eye_R",(1,1,1))),(31,S("Eye_R",(1,1,0.1))),(34,S("Eye_R",(1,1,1))),(49,S("Eye_R",(1,1,1)))]},
    })
    add_clip("sleep", {
        "Body":       {"scale": [(1,S("Body",(1,1,1))),(25,S("Body",(1.03,1.03,1.07))),(49,S("Body",(1,1,1)))]},
        "Head":       {"rotation_euler": [(1,R("Head",0.40)),(25,R("Head",0.44)),(49,R("Head",0.40))]},
        "TailPivot":  {"rotation_euler": [(1,R("TailPivot",0,0,-0.05)),(25,R("TailPivot",0,0,0.05)),(49,R("TailPivot",0,0,-0.05))]},
        "EarL_Pivot": {"rotation_euler": [(1,R("EarL_Pivot",0.25)),(25,R("EarL_Pivot",0.28)),(49,R("EarL_Pivot",0.25))]},
        "EarR_Pivot": {"rotation_euler": [(1,R("EarR_Pivot",0.25)),(25,R("EarR_Pivot",0.28)),(49,R("EarR_Pivot",0.25))]},
        "Eye_L":      {"scale": [(1,S("Eye_L",(1,1,0.08))),(25,S("Eye_L",(1,1,0.10))),(49,S("Eye_L",(1,1,0.08)))]},
        "Eye_R":      {"scale": [(1,S("Eye_R",(1,1,0.08))),(25,S("Eye_R",(1,1,0.10))),(49,S("Eye_R",(1,1,0.08)))]},
    })
    scene.frame_start, scene.frame_end = 1, 49
    log("animations built: idle, sleep")

    # ---- preview renders (Workbench: quick and GPU-safe)
    cam = target = None
    try:
        cam_d = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cam_d); bpy.context.collection.objects.link(cam)
        cam_d.lens = 70; scene.camera = cam
        target = bpy.data.objects.new("Target", None); bpy.context.collection.objects.link(target); target.location = (0,0,1.0)
        c = cam.constraints.new('TRACK_TO'); c.target = target; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        scene.render.engine = 'BLENDER_WORKBENCH'
        sh = scene.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
        scene.render.resolution_x, scene.render.resolution_y = 700, 800
        scene.world = scene.world or bpy.data.worlds.new("W")
        scene.world.color = (0.80, 0.90, 0.85)
        try: scene.view_settings.view_transform = 'Standard'
        except Exception as e: log("view transform note:", e)
        for o in bpy.data.objects:
            if o.animation_data:
                for t in o.animation_data.nla_tracks: t.mute = (t.name == 'sleep')
        scene.frame_set(1)
        for label, loc in (("front", (0,-6.0,1.7)), ("three_quarter", (3.6,-5.0,2.2))):
            cam.location = loc; bpy.context.view_layer.update()
            scene.render.filepath = os.path.join(OUT, f"preview_{label}.png")
            bpy.ops.render.render(write_still=True)
        for a in (acc[0], acc[2]): a.hide_render = False; a.hide_viewport = False
        cam.location = (0,-6.0,1.9); bpy.context.view_layer.update()
        scene.render.filepath = os.path.join(OUT, "preview_accessories.png")
        bpy.ops.render.render(write_still=True)
        for a in acc: a.hide_render = True
        for o in bpy.data.objects:
            if o.animation_data:
                for t in o.animation_data.nla_tracks: t.mute = False
        log("previews rendered")
    except Exception:
        log("preview failed:\n" + traceback.format_exc())

    # ---- save + export
    blend = os.path.join(OUT, "pip.blend")
    try:
        bpy.ops.wm.save_as_mainfile(filepath=blend); log("saved", blend)
    except Exception: log("save failed:\n" + traceback.format_exc())
    glb = os.path.join(OUT, "pip.glb")
    for a in acc: a.hide_viewport = False
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.objects:
        if o.name not in ("Cam", "Target"): o.select_set(True)
    kw = dict(filepath=glb, export_format='GLB', use_selection=True, export_animations=True, export_apply=False, export_cameras=False, export_lights=False)
    try:
        try:
            bpy.ops.export_scene.gltf(export_animation_mode='NLA_TRACKS', export_vertex_color='ACTIVE', **kw); log("exported with NLA_TRACKS + vertex colour")
        except TypeError:
            log("vertex colour option not accepted, exporting without")
            bpy.ops.export_scene.gltf(export_animation_mode='NLA_TRACKS', **kw); log("exported with NLA_TRACKS")
    except Exception:
        log("NLA export failed:\n" + traceback.format_exc())
        bpy.ops.export_scene.gltf(**kw); log("exported with defaults")
    log("glb size", os.path.getsize(glb), "bytes")

try:
    main(); log("DONE")
except Exception:
    log("FAILED:\n" + traceback.format_exc())
