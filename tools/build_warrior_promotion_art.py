"""Build Warrior promotion models from local Civ IV art with .venv-art Python."""

import argparse
import io
import math
from pathlib import Path
import struct
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image
from build_arctic_art import mesh
from build_slave_art import Assets, MOD
from generate_unit_promotions import load_paths, model_variants, validate_idle_animation, write_generated
from pyffi.formats.nif import NifFormat as Nif


AXEMAN_ART = Path('Art/Units/Axeman')
SHIELD_ART = Path('Art/Units/Swordsman')
AXEMAN_GRIPS = (b'Axeman_Axe_Primary', b'Axeman_Axe_Secondary')
MODEL = load_paths()['UNIT_WARRIOR']['model']
VARIANTS = model_variants(MODEL)


def face_surface(data, head):
    root = data.roots[0]
    triangles = []
    for shape in data.blocks:
        if not isinstance(shape, Nif.NiGeometry) or not shape.skin_instance:
            continue
        if head not in shape.skin_instance.bones:
            continue
        head_index = list(shape.skin_instance.bones).index(head)
        weights = shape.get_vertex_weights()
        mask = {i for i, vertex in enumerate(weights)
                if any(bone == head_index and weight > 0.5 for bone, weight in vertex)}
        rest, _ = shape.get_skin_deformation()
        transform = shape.get_transform(root)
        vertices = [(v * transform).as_tuple() for v in rest]
        triangles.extend(tuple(vertices[i] for i in tri) for tri in shape.data.get_triangles()
                         if all(i in mask for i in tri))
    if not triangles:
        raise ValueError('Warrior has no skinned face')
    return triangles


def face_depth(triangles, x, z):
    """Project from in front of the Warrior onto the outermost face triangle."""
    front = None
    for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in triangles:
        determinant = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        if abs(determinant) < 0.00001:
            continue
        a = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / determinant
        b = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / determinant
        c = 1 - a - b
        if min(a, b, c) >= -0.00001:
            y = a * ay + b * by + c * cy
            front = y if front is None else min(front, y)
    return front


def face_strip(head, inverse, surface, name, left, right, center, width, slope, offset, color, taper=0):
    """Lay a subdivided strip on the posed face and attach it to the head bone."""
    columns = max(3, math.ceil((right - left) / 0.30))
    rows = max(2, math.ceil(width / 0.30))
    vertices = []
    strips = []
    for column in range(columns + 1):
        fraction = column / columns
        x = left + (right - left) * fraction
        thickness = width * (1 - 0.8 * (fraction if taper > 0 else 1 - fraction)) if taper else width
        strip = []
        for row in range(rows + 1):
            z = center + slope * (x - (left + right) / 2) + thickness * (row / rows - 0.5)
            y = face_depth(surface, x, z)
            strip.append(None if y is None else len(vertices))
            if y is not None:
                point = Nif.Vector3()
                point.x, point.y, point.z = x, y - offset, z
                vertices.append((point * inverse).as_tuple())
        strips.append(strip)
    triangles = []
    for first, second in zip(strips, strips[1:]):
        for row in range(rows):
            for triangle in ((first[row], second[row], second[row + 1]),
                             (first[row], second[row + 1], first[row + 1])):
                if None not in triangle:
                    triangles.append(triangle)
    if not triangles:
        raise ValueError(f'{name} does not meet the face')
    head.add_child(mesh(name, vertices, triangles, color))


def decorate_face(data, head, paint, healer):
    surface = face_surface(data, head)
    inverse = head.get_transform(data.roots[0]).get_inverse()
    if paint:
        for side in (-1, 1):
            left, right = sorted((side * 1.0, side * 5.35))
            face_strip(head, inverse, surface, 'Indigo eye tattoo', left, right,
                       109.9, 3.0, 0.70 * side, 0.46, (0.10, 0.18, 0.35), taper=-side)
            left, right = sorted((side * 1.6, side * 4.9))
            face_strip(head, inverse, surface, 'Indigo cheek tattoo', left, right,
                       106.65, 2.55, 0.87 * side, 0.46, (0.10, 0.18, 0.35), taper=-side)
    if healer:
        # A broad cloth strip with a brick-red cross stitched into the middle.
        face_strip(head, inverse, surface, 'Healer bandana', -5.8, 5.8,
                   114.0, 3.2, 0, 0.44, (0.74, 0.62, 0.44))
        face_strip(head, inverse, surface, 'Bandana cross horizontal', -1.60, 1.60,
                   114.0, 0.80, 0, 0.60, (0.66, 0.10, 0.075))
        face_strip(head, inverse, surface, 'Bandana cross vertical', -0.39, 0.39,
                   114.0, 2.45, 0, 0.61, (0.66, 0.10, 0.075))


def ring_mesh(name, rings, color, closed=False):
    """Join equally sampled rings and cap the ends unless they form a loop."""
    segments = len(rings[0])
    vertices = [point for ring in rings for point in ring]
    triangles = []
    for ring in range(len(rings) if closed else len(rings) - 1):
        following = (ring + 1) % len(rings)
        for i in range(segments):
            j = (i + 1) % segments
            a, b = ring * segments + i, ring * segments + j
            c, d = following * segments + j, following * segments + i
            triangles.extend(((a, b, c), (a, c, d)))
    if not closed:
        for ring, reverse in ((0, True), (len(rings) - 1, False)):
            center = len(vertices)
            vertices.append(tuple(np.mean(rings[ring], axis=0)))
            for i in range(segments):
                a = ring * segments + i
                b = ring * segments + (i + 1) % segments
                triangles.append((center, b, a) if reverse else (center, a, b))
    return mesh(name, vertices, triangles, color)


def add_legendary_cape(data, spine, weapon):
    """Drape a folded, hip-length cape over the shoulders of the shared Warrior rig."""
    inverse = spine.get_transform(data.roots[0]).get_inverse()
    body = warrior_body(data)
    transform = body.get_transform(data.roots[0])
    vertices = [(vertex * transform).as_tuple() for vertex in body.get_skin_deformation()[0]]
    chest = [tuple(vertices[i] for i in triangle) for triangle in body.data.get_triangles()
             if min(vertices[i][2] for i in triangle) < 99 and max(vertices[i][2] for i in triangle) > 90]
    heavy_club = weapon in ('WARRIOR_CLUB', 'WARRIOR_SPIKES')
    # Relative upper-spine pitch in the stock Axeman and Warrior idles,
    # measured against the Swordsman idle used by the shield.
    pitch = math.radians(-51 if heavy_club else -25 if weapon is None else 0)
    cosine, sine = math.cos(pitch), math.sin(pitch)
    # Ease the cloth past the hips before letting it hang at the shield's
    # angle. The Axeman's forward lean needs more room than the Warrior's.
    clearance = ((0, 0, 0, 5.6, 12.5, 16.5, 16.5, 16.5, 16.5) if heavy_club else
                 (0, 0, 0, 1.8, 4, 5.5, 5.5, 5.5, 5.5))
    # +Y is the back. The first two rows wrap forward at the shoulders,
    # leaving a neckline cutout in the middle. Lower rows flare off the hips.
    profile = (
        # Half-width, depth, height, neckline depth, edge sweep, edge drop, fold depth
        (14.5,  -7.7, 99.0, 18.7,  0.0, 2.3, 0.0),
        (16.3,   2.0, 101.5, 10.0,  0.0, 0.5, 0.2),
        (16.5,  15.0,  96.5,  0.0,  5.2, 1.5, 0.5),
        (15.8,  17.0,  87.0,  0.0,  4.2, 1.0, 0.9),
        (15.0,  21.0,  72.0,  0.0,  3.4, 0.5, 1.5),
        (16.3,  25.5,  59.0,  0.0,  3.7, 0.2, 1.9),
        (17.2,  27.1,  55.0,  0.0,  4.0, 0.0, 2.1),
        (17.6,  28.1,  52.3,  0.0,  4.2, 0.0, 2.2),
        (17.8,  28.6,  51.0,  0.0,  4.3, 0.0, 2.2),
    )
    columns = 21
    rows = []
    for index, (width, depth, height, cutout, sweep, drop, fold) in enumerate(profile):
        row = []
        for column in range(columns):
            across = 2 * column / (columns - 1) - 1
            neckline = max(0, 1 - (across / 0.77) ** 2) ** 0.65
            pleat = math.cos(2.5 * math.tau * across + 0.35 * height / 10)
            point = Nif.Vector3()
            point.x = width * across
            point.y = depth + cutout * neckline - sweep * across ** 2 + fold * pleat
            point.z = height - drop * abs(across) + fold * (0.50 * across + 0.22 * pleat)
            if index == 0 and abs(across) >= 0.8:
                chest_depth = face_depth(chest, point.x, point.z)
                if chest_depth is not None:
                    point.y = min(point.y, chest_depth - 1.4)
            if index > 2 and pitch:
                # Pivot the hanging panel below the collar.
                y, z = point.y - 15 + clearance[index], point.z - 96.5
                point.y = 15 + y * cosine - z * sine
                point.z = 96.5 + y * sine + z * cosine
            row.append((point * inverse).as_tuple())
        rows.append(row)

    for name, band, color in (
        ('Legendary red cape', rows[:7], (0.57, 0.066, 0.053)),
        ('Legendary woven border', rows[6:8], (0.80, 0.49, 0.17)),
        ('Legendary cape hem', rows[7:9], (0.37, 0.045, 0.036)),
    ):
        vertices = [point for row in band for point in row]
        triangles = []
        for row in range(len(band) - 1):
            for column in range(columns - 1):
                a = row * columns + column
                b = a + columns
                triangles.extend(((a, a + 1, b + 1), (a, b + 1, b)))
        # Give each side independent normals so the folds are lit from either side.
        size = len(vertices)
        reverse = [(a + size, c + size, b + size) for a, b, c in triangles]
        spine.add_child(mesh(name, vertices * 2, triangles + reverse, color))

    add_cape_clasp(spine, inverse, chest)


def add_cape_clasp(spine, inverse, chest):
    """Fasten the cape at the collar with a narrow leather cord and bronze brooch."""
    def local(x, y, z):
        point = Nif.Vector3()
        point.x, point.y, point.z = x, y, z
        return (point * inverse).as_tuple()

    center_z = 92.4
    centers = []
    for column in range(-10, 11):
        across = column / 10
        x, z = 13.1 * across, center_z + 4.7 * across ** 2
        depth = face_depth(chest, x, z)
        centers.append((x, min(-7.7, depth - 1.7) if depth is not None else -7.7, z))
    cord = [[local(x, y + 0.75 * math.cos(i * math.tau / 8), z + 0.9 * math.sin(i * math.tau / 8))
             for i in range(8)] for x, y, z in centers]
    spine.add_child(ring_mesh('Legendary clasp cord', cord, (0.27, 0.13, 0.075)))

    _, center_y, _ = centers[len(centers) // 2]
    for name, profile, color in (
        ('Legendary bronze clasp', ((-0.1, 2.05), (0.65, 2.8), (1.45, 2.5)), (0.79, 0.48, 0.17)),
        ('Legendary clasp boss', ((1.38, 1.4), (1.95, 1.15), (2.18, 0.65)), (0.97, 0.69, 0.31)),
    ):
        rings = [[local(radius * math.cos(i * math.tau / 12), center_y - offset,
                        center_z + radius * math.sin(i * math.tau / 12)) for i in range(12)]
                 for offset, radius in profile]
        spine.add_child(ring_mesh(name, rings, color))


def body_texture(body):
    return next(block for block in body.tree()
                if isinstance(block, Nif.NiSourceTexture) and block.file_name.lower().endswith(b'.dds'))


def warrior_body(data):
    return max((shape for shape in data.blocks if isinstance(shape, Nif.NiGeometry) and shape.skin_instance),
               key=lambda shape: shape.data.num_vertices)


def camouflage_texture(data, body, original):
    """Bake new pigment into the body's diffuse UVs, retaining its alpha mask."""
    with Image.open(io.BytesIO(original)) as texture:
        rgba = np.array(texture.convert('RGBA'))
    height, width = rgba.shape[:2]
    red, green, blue = rgba[:, :, :3].astype(float).transpose((2, 0, 1))
    skin = (red >= 88) & (red >= 1.08 * green) & (green >= 1.07 * blue)
    painted = np.zeros((height, width), dtype=np.uint8)
    face = np.zeros_like(painted, dtype=bool)
    posed, _ = body.get_skin_deformation()
    transform = body.get_transform(data.roots[0])
    positions = np.array([(vertex * transform).as_tuple() for vertex in posed])
    uv = np.array([(coord.u * width - 0.5, coord.v * height - 0.5) for coord in body.data.uv_sets[0]])
    head = next(i for i, bone in enumerate(body.skin_instance.bones) if bone.name == b'BIP Head')
    head_vertices = np.array([dict(weights).get(head, 0) > 0.45 for weights in body.get_vertex_weights()])
    for triangle in body.data.get_triangles():
        indices = list(triangle)
        coords = uv[indices]
        low = np.maximum(0, np.ceil(coords.min(axis=0)).astype(int))
        high = np.minimum((width - 1, height - 1), np.floor(coords.max(axis=0)).astype(int))
        if np.any(high < low):
            continue
        a, b, c = coords
        u, v = np.meshgrid(np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1))
        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 0.00001:
            continue
        w1 = ((b[1] - c[1]) * (u - c[0]) + (c[0] - b[0]) * (v - c[1])) / det
        w2 = ((c[1] - a[1]) * (u - c[0]) + (a[0] - c[0]) * (v - c[1])) / det
        w3 = 1 - w1 - w2
        inside = (w1 >= -0.00001) & (w2 >= -0.00001) & (w3 >= -0.00001)
        if np.any(head_vertices[indices]):
            face[v[inside], u[inside]] = True
            continue
        x, y, z = np.einsum('ijk,kl->lij', np.stack((w1, w2, w3), axis=-1), positions[indices])
        exposed = inside & skin[v, u] & (z > 13) & (z < 101)
        pattern = (np.sin(0.28*x + 0.13*z) + 0.70 * np.sin(0.24*y - 0.30*z) +
                   0.58 * np.cos(0.35*x - 0.21*y - 0.15*z))
        olive = exposed & (pattern > 0.05)
        earth = exposed & (pattern < -0.57)
        painted[v[olive], u[olive]] = 1
        painted[v[earth], u[earth]] = 2
    painted[face] = 0
    if not np.any(painted == 1) or not np.any(painted == 2):
        raise ValueError('Camouflage did not reach both pigment masks')
    # Mix with the original shading instead of flattening the painted skin.
    luminosity = (0.25 * red + 0.62 * green + 0.13 * blue) / 140
    for index, pigment in enumerate(((55, 81, 33), (105, 78, 42)), 1):
        mask = painted == index
        tint = luminosity[mask, None] * np.array(pigment)
        rgba[mask, :3] = np.clip(0.16 * rgba[mask, :3] + 0.84 * tint, 0, 255).astype(np.uint8)
    return Image.fromarray(rgba)


def diffuse_dds(image):
    """Write BGRA DDS mipmaps without changing the source alpha through compression."""
    first = io.BytesIO()
    image.save(first, format='DDS')
    header = bytearray(first.getvalue()[:128])
    levels = [first.getvalue()[128:]]
    while image.width > 1 or image.height > 1:
        image = image.resize((max(1, image.width // 2), max(1, image.height // 2)), Image.Resampling.BOX)
        levels.append(image.tobytes('raw', 'BGRA'))
    struct.pack_into('<I', header, 8, struct.unpack_from('<I', header, 8)[0] | 0x20000)
    struct.pack_into('<I', header, 28, len(levels))
    struct.pack_into('<I', header, 108, 0x401008)
    return bytes(header) + b''.join(levels)


def bake_camouflage(assets, data, source, directory):
    body = warrior_body(data)
    texture = body_texture(body)
    original_name = texture.file_name.decode('ascii')
    original = assets.texture(original_name, source)
    path = directory / (Path(original_name).stem + '_camouflage.dds')
    write_generated(path, diffuse_dds(camouflage_texture(data, body, original)))
    texture.file_name = path.relative_to(MOD / 'Assets').as_posix().encode('ascii')


def add_shield(socket):
    """Fit the round shield and its backing straps to the animated shield mount."""
    segments = 20
    for name, rings, color in (
        ('Wooden shield', ((0, 10.1), (16.2, 10.1), (17.3, 8.7), (17.3, 6.7), (0, 6.7)),
         (0.42, 0.24, 0.12)),
        ('Rawhide shield rim', ((15.2, 10.3), (17.0, 10.3), (17.5, 8.8), (17.5, 6.6), (15.7, 6.6)),
         (0.65, 0.46, 0.26)),
        ('Shield boss', ((0, 14), (2.2, 13.7), (3.5, 12.5), (4.0, 10.1)), (0.36, 0.31, 0.24)),
    ):
        vertices = []
        for radius, z in rings:
            for index in range(segments):
                angle = math.tau * index / segments
                vertices.append((radius * math.cos(angle), radius * math.sin(angle), z))
        triangles = []
        for ring in range(len(rings) - 1):
            for index in range(segments):
                a = ring * segments + index
                b = ring * segments + (index + 1) % segments
                triangles.extend(((a, a + segments, b + segments), (a, b + segments, b)))
        socket.add_child(mesh(name, vertices, triangles, color))

    # In the donor guard and strikes, the left wrist sits near X=-10 on the
    # back of the shield. The second strap braces the inner forearm.
    for name, center, reach, width, grip in (
            ('Shield hand grip', -11.9, 6.5, 2.4, 1.8),
            ('Shield forearm strap', 3.5, 10.0, 3.7, 0.6)):
        vertices = [(center + side * width / 2, y, z)
                    for y, z in ((-reach, 6.6), (-0.62*reach, grip), (0.62*reach, grip), (reach, 6.6))
                    for side in (-1, 1)]
        triangles = [(i, i+2, i+1) for i in (0, 2, 4)] + [(i+1, i+2, i+3) for i in (0, 2, 4)]
        socket.add_child(mesh(name, vertices, triangles, (0.25, 0.13, 0.075)))


def original_club(data, nodes):
    mount = nodes.get(b'Warrior_Club')
    if mount is not None:
        return next(shape for shape in mount.children if isinstance(shape, Nif.NiGeometry) and shape.name != b'Bone')
    # The Greco-Roman model skins the original mesh directly to the right hand.
    return next(shape for shape in data.blocks if isinstance(shape, Nif.NiGeometry) and shape.skin_instance and
                list(shape.skin_instance.bones) == [nodes[b'BIP R Hand']])


def add_shield_club(data, nodes, grip):
    root = data.roots[0]
    original = original_club(data, nodes)
    source = next(block.file_name.decode('ascii') for block in original.tree() if isinstance(block, Nif.NiSourceTexture))
    if source.endswith('_camouflage.dds'):
        source = Path(source).stem.removesuffix('_camouflage') + '.dds'
    posed = original.get_skin_deformation()[0] if original.skin_instance else original.data.vertices
    from_mesh = original.get_transform(root) * nodes[b'BIP R Hand'].get_transform(root).get_inverse()
    vertices = np.array([(vertex * from_mesh).as_tuple() for vertex in posed])
    vertices -= vertices.mean(axis=0)
    _, _, axes = np.linalg.svd(vertices, full_matrices=False)
    shaft = vertices @ axes[0]
    radius = np.linalg.norm(vertices - shaft[:, None] * axes[0], axis=1)
    if radius[shaft < np.quantile(shaft, 0.26)].mean() > radius[shaft > np.quantile(shaft, 0.74)].mean():
        axes[0] *= -1
        shaft *= -1
    radial = vertices @ np.stack((axes[1], np.cross(axes[0], axes[1]))).T
    radial -= radial[shaft <= np.quantile(shaft, 0.22)].mean(axis=0)
    points = np.column_stack((radial[:, 0], shaft - shaft.min() - 11, -radial[:, 1]))
    uv = [(coord.u, coord.v) for coord in original.data.uv_sets[0]]
    grip.add_child(mesh('Shield Warrior club', points, original.data.get_triangles(), (1.0, 1.0, 1.0), source, uvs=uv))
    root.find_chain(original)[-2].remove_child(original)


def add_heavy_club(data, nodes, grips, spiked):
    mount = nodes.get(b'Warrior_Club')
    if mount is not None:
        for shape in list(mount.children):
            if isinstance(shape, Nif.NiGeometry):
                mount.remove_child(shape)
    else:
        original = original_club(data, nodes)
        data.roots[0].find_chain(original)[-2].remove_child(original)

    angles = [i * math.tau / 12 for i in range(12)]
    profile = ((-16, 2.8), (-13, 3.5), (-9, 2.65), (12, 2.8), (27, 4.3),
               (44, 6.8), (53, 8.8), (63, 9.6), (70, 8.2), (74, 4.9), (75, 1.9))
    wood = [[(radius * math.cos(a), radius * math.sin(a), z) for a in angles]
            for z, radius in profile]
    wrap = [[(radius * math.cos(a), radius * math.sin(a), z + height) for a in angles]
            for z in range(-8, 11, 3)
            for height, radius in ((0, 2.66), (0.45, 3.05), (2.05, 3.05), (2.55, 2.66))]
    for grip in grips:
        grip.add_child(ring_mesh('Heavy hardwood club', wood, (0.43, 0.24, 0.095)))
        grip.add_child(ring_mesh('Leather club grip', wrap, (0.29, 0.15, 0.084)))
        if spiked:
            add_club_spikes(grip)


def add_club_spikes(grip):
    spikes = []
    faces = []
    for z, base_radius, stagger in ((52, 7.0, 0), (64, 7.9, math.pi / 5)):
        for index in range(5):
            angle = index * math.tau / 5 + stagger
            x, y = math.cos(angle), math.sin(angle)
            first = len(spikes)
            for across, offset in ((-2.3, -2.6), (2.3, -2.6), (2.3, 2.6), (-2.3, 2.6)):
                spikes.append((x * base_radius - y * across, y * base_radius + x * across, z + offset))
            spikes.append((x * (base_radius + 7.2), y * (base_radius + 7.2), z + 2.5))
            faces.extend((first + edge, first + (edge + 1) % 4, first + 4) for edge in range(4))
    grip.add_child(mesh('Flint club spikes', spikes, faces, (0.66, 0.69, 0.65)))


def donor_sockets(assets, filename, names):
    donor = Nif.Data()
    donor.read(io.BytesIO(assets.read(f'base:{filename}')))
    root = donor.roots[0]
    result = {}
    for node in root.tree():
        if not isinstance(node, Nif.NiNode) or node.name not in names:
            continue
        parent = root.find_chain(node)[-2]
        controller = next((c for c in node.get_controllers() if isinstance(c, Nif.NiVisController)), None)
        fields = ('flags', 'frequency', 'phase', 'start_time', 'stop_time')
        visibility = None if controller is None else {field: getattr(controller, field) for field in fields}
        result[node.name] = (parent.name, node.get_transform(parent), visibility)
    if set(result) != set(names):
        raise ValueError(f'Missing weapon or shield sockets in {filename}')
    return result


def build_weapon_animations(assets, folder, donor, output):
    kfm = assets.read(f'base:{folder / (donor + ".kfm")}')
    validate_idle_animation(kfm, folder / (donor + '.kfm'))
    # Keep the KFM beside the original animation paths so its KF references
    # resolve against the base game files during animation playback.
    target = MOD / 'Assets' / folder / output
    target.parent.mkdir(parents=True, exist_ok=True)
    write_generated(target, kfm)


def add_socket(nodes, name, donor):
    parent, transform, visibility = donor
    socket = Nif.NiNode()
    socket.name = name
    socket.flags = 22
    socket.set_transform(transform)
    if name in AXEMAN_GRIPS and visibility is not None:
        controller = Nif.NiVisController()
        for field, value in visibility.items():
            setattr(controller, field, value)
        socket.add_controller(controller)
        if name == AXEMAN_GRIPS[1]:
            socket.flags |= 1  # Start hidden until the handoff animation.
    nodes[parent].add_child(socket)
    return socket


def build_model(assets, relative, sockets, variants):
    prefix = 'bts' if (assets.roots['bts'] / relative).is_file() else 'base'
    source = f'{prefix}:{relative}'
    original = assets.read(source)
    target = MOD / 'Assets' / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    painted_models = {0: original}
    paint_choices = [None] + MODEL['layers']['paint']
    paint_levels = {variant: paint_choices.index(VARIANTS[variant].layers['paint']) for variant in variants}
    if any(paint_levels.values()):
        painted = Nif.Data()
        painted.read(io.BytesIO(original))
        head = next(node for node in painted.blocks if isinstance(node, Nif.NiNode) and node.name == b'BIP Head')
        decorate_face(painted, head, paint=True, healer=False)
        output = io.BytesIO()
        painted.write(output)
        painted_models[1] = output.getvalue()
        if 2 in paint_levels.values():
            bake_camouflage(assets, painted, source, target.parent)
            output = io.BytesIO()
            painted.write(output)
            painted_models[2] = output.getvalue()
    for variant in variants:
        data = Nif.Data()
        paint = paint_levels[variant]
        data.read(io.BytesIO(painted_models[paint]))
        nodes = {node.name: node for node in data.blocks if isinstance(node, Nif.NiNode)}
        state = VARIANTS[variant].layers
        weapon = state['weapon']
        if state['healer']:
            decorate_face(data, nodes[b'BIP Head'], paint=False, healer=True)
        if state['legendary']:
            add_legendary_cape(data, nodes[b'BIP Spine1'], weapon)
        if weapon == 'WARRIOR_SHIELD':
            shield = add_socket(nodes, b'Swordsman_Shield', sockets[b'Swordsman_Shield'])
            grip = add_socket(nodes, b'Swordsman_Sword', sockets[b'Swordsman_Sword'])
            add_shield(shield)
            add_shield_club(data, nodes, grip)
        elif weapon in ('WARRIOR_CLUB', 'WARRIOR_SPIKES'):
            grips = [add_socket(nodes, name, sockets[name]) for name in AXEMAN_GRIPS]
            add_heavy_club(data, nodes, grips, spiked=weapon == 'WARRIOR_SPIKES')
        output = io.BytesIO()
        data.write(output)
        write_generated(variant_path(target, variant), output.getvalue())


def variant_path(target, variant):
    return target.with_name(f'{target.stem}{MODEL["suffix"]}{variant}{target.suffix}')


def check_model(relative, variant):
    path = variant_path(MOD / 'Assets' / relative, variant)
    data = Nif.Data()
    with path.open('rb') as source:
        data.read(source)
    state = VARIANTS[variant].layers
    named = {node.name: node for node in data.blocks if hasattr(node, 'name')}
    cape_parts = (b'Legendary red cape', b'Legendary woven border', b'Legendary cape hem',
                  b'Legendary clasp cord', b'Legendary bronze clasp', b'Legendary clasp boss')
    checks = {
        b'Indigo eye tattoo': bool(state['paint']),
        b'Healer bandana': bool(state['healer']),
        b'Wooden shield': state['weapon'] == 'WARRIOR_SHIELD',
        b'Shield hand grip': state['weapon'] == 'WARRIOR_SHIELD',
        b'Shield forearm strap': state['weapon'] == 'WARRIOR_SHIELD',
        AXEMAN_GRIPS[0]: state['weapon'] in ('WARRIOR_CLUB', 'WARRIOR_SPIKES'),
        AXEMAN_GRIPS[1]: state['weapon'] in ('WARRIOR_CLUB', 'WARRIOR_SPIKES'),
        b'Flint club spikes': state['weapon'] == 'WARRIOR_SPIKES',
        **dict.fromkeys(cape_parts, bool(state['legendary'])),
    }
    for name, expected in checks.items():
        if (name in named) != expected:
            raise ValueError(f'{path.name}: unexpected model layout for {name.decode()}')
    if any(name.startswith(b'Legendary ') and name not in cape_parts for name in named):
        raise ValueError(f'{path.name}: unexpected legendary attachment')
    if state['legendary']:
        spine = named[b'BIP Spine1']
        if any(named[name] not in spine.children for name in cape_parts):
            raise ValueError(f'{path.name}: the legendary cape must follow the upper spine')
        cape = named[cape_parts[0]]
        hem = named[b'Legendary cape hem']
        cape_transform = cape.get_transform(data.roots[0])
        hem_transform = hem.get_transform(data.roots[0])
        shoulder = max((vertex * cape_transform).z for vertex in cape.data.vertices)
        if not 99 < shoulder < 104 or any(
                point.z >= 60 or not 42 < math.hypot(point.y - 15, point.z - 96.5) < 58
                for point in (vertex * hem_transform for vertex in hem.data.vertices)):
            raise ValueError(f'{path.name}: the cape must reach from the shoulders to hip length')
        clasp = named[b'Legendary bronze clasp']
        clasp_transform = clasp.get_transform(data.roots[0])
        if any(abs(point.x) > 3 or point.y > -7 or not 89 < point.z < 96
               for point in (vertex * clasp_transform for vertex in clasp.data.vertices)):
            raise ValueError(f'{path.name}: the clasp must sit at the front of the collar')
    if state['weapon'] == 'WARRIOR_SHIELD':
        club = named[b'Shield Warrior club']
        if len(club.data.uv_sets) != 1 or not body_texture(club).file_name:
            raise ValueError(f'{path.name}: the stock club texture is missing')
        shield = named[b'Swordsman_Shield']
        if shield not in named[b'BIP L Forearm'].children or named[b'Swordsman_Sword'] not in named[b'BIP R Hand'].children:
            raise ValueError(f'{path.name}: the shield or weapon mount is attached to the wrong bone')
    elif state['weapon']:
        primary, secondary = (named[name] for name in AXEMAN_GRIPS)
        if (primary not in named[b'BIP L Hand'].children or secondary not in named[b'BIP R Hand'].children or
                not all(isinstance(node.controller, Nif.NiVisController) for node in (primary, secondary)) or
                primary.flags & 1 or not secondary.flags & 1):
            raise ValueError(f'{path.name}: invalid Axeman club handoff mounts')
        for grip in (primary, secondary):
            names = [child.name for child in grip.children]
            if (names.count(b'Heavy hardwood club') != 1 or b'Leather club grip' not in names or
                    (b'Flint club spikes' in names) != (state['weapon'] == 'WARRIOR_SPIKES')):
                raise ValueError(f'{path.name}: invalid equipment on {grip.name.decode()}')
        if b'Warrior_Club' in named and any(isinstance(child, Nif.NiGeometry) for child in named[b'Warrior_Club'].children):
            raise ValueError(f'{path.name}: stock club geometry is still attached')
    diffuse = body_texture(warrior_body(data)).file_name.decode('ascii')
    camouflage = diffuse.endswith('_camouflage.dds')
    if camouflage != (state['paint'] == 'WARRIOR_CAMOUFLAGE'):
        raise ValueError(f'{path.name}: unexpected body texture {diffuse}')
    if camouflage and not (MOD / 'Assets' / diffuse).is_file():
        raise ValueError(f'{path.name}: missing body texture {diffuse}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--art-tag', action='append', choices=MODEL['art_tags'], help='Limit to one or more base models')
    parser.add_argument('--variant', type=int, action='append', choices=sorted(VARIANTS.keys() - {0}),
                        help='Limit to one or more model variants')
    parser.add_argument('--check', action='store_true', help='Read and verify existing variants without regenerating them')
    args = parser.parse_args()
    tags = args.art_tag or MODEL['art_tags']
    variants = args.variant or sorted(VARIANTS.keys() - {0})
    if not args.check:
        assets = Assets()
        sockets = {}
        weapons = {VARIANTS[variant].layers['weapon'] for variant in variants}
        if weapons & {'WARRIOR_CLUB', 'WARRIOR_SPIKES'}:
            sockets.update(donor_sockets(assets, AXEMAN_ART / 'Axeman.nif', set(AXEMAN_GRIPS)))
            build_weapon_animations(assets, AXEMAN_ART, 'Axeman', 'WarriorAxeman.kfm')
        if 'WARRIOR_SHIELD' in weapons:
            sockets.update(donor_sockets(assets, SHIELD_ART / 'Swordsman.nif', {b'Swordsman_Shield', b'Swordsman_Sword'}))
            build_weapon_animations(assets, SHIELD_ART, 'Swordsman', 'WarriorShield.kfm')
    art = ET.parse(MOD / 'Assets/XML/Art/CIV4ArtDefines_Unit.xml').getroot()
    entries = {entry.findtext('{*}Type'): entry for entry in art.findall('.//{*}UnitArtInfo')}
    paths = {Path(entries[tag].findtext('{*}' + field)) for tag in tags for field in ('NIF', 'SHADERNIF')}
    for path in sorted(paths):
        if not args.check:
            build_model(assets, path, sockets, variants)
        for variant in variants:
            check_model(path, variant)
    print(f'Verified {len(paths) * len(variants)} Warrior model variants.')


if __name__ == '__main__':
    main()
