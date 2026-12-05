"""Orthogonal routes for the visible prerequisite arrows in the tech chooser."""

import heapq


LAYOUT_UNIT = 3
TRACK = 3 * LAYOUT_UNIT
ROW_HEIGHT = 12 * LAYOUT_UNIT
TILE_SIZE = 8  # Native size of the stock arrow textures.
CARD_TOP = -1
CARD_HEIGHT = 23 * LAYOUT_UNIT
TRACKS_PER_ROW = ROW_HEIGHT // TRACK
TRACKS_PER_COLUMN = 28
CENTER_SLOT = 3
PAIR_OFFSETS = {CENTER_SLOT - 1: TRACK // 2, CENTER_SLOT + 1: -(TRACK + 1) // 2}


def scale_track_y(y, row_height, card_height):
    """Scale tracks in opposite directions from each card's centerline."""
    track_center = CARD_TOP + CENTER_SLOT * TRACK + LAYOUT_UNIT
    half_row = ROW_HEIGHT // 2
    row, offset = divmod(y - track_center + half_row, ROW_HEIGHT)
    offset -= half_row
    distance = (abs(offset) * row_height + half_row) // ROW_HEIGHT
    if offset < 0:
        distance = -distance
    return CARD_TOP + card_height // 2 + row * row_height + distance


def _port_slots(neighbors, straight):
    """Reserve the center for a straight arrow, or mirror the group around it."""
    count = len(neighbors)
    if straight is not None:
        first = CENTER_SLOT - neighbors.index(straight)
        return range(first, first + count)
    half = count // 2
    return (list(range(CENTER_SLOT - half, CENTER_SLOT)) +
            list(range(CENTER_SLOT + (count % 2 == 0), CENTER_SLOT + half + 1)))


def _ports_and_obstacles(positions, edges):
    incoming, outgoing = {}, {}
    for source, target in edges:
        outgoing.setdefault(source, []).append(target)
        incoming.setdefault(target, []).append(source)
    starts, ends, blocked, port_offsets = {}, {}, set(), {}
    for tech, (column, row) in positions.items():
        column_start = (column - 1) * TRACKS_PER_COLUMN
        row_start = (row - 1) * TRACKS_PER_ROW
        # Reserve the seven tracks around the card's center. The next track
        # runs halfway between two cards spaced two grid rows apart.
        for x in range(column_start + 2, column_start + 25):
            for y in range(row_start, row_start + 7):
                blocked.add((x, y))
    straight_out, straight_in = {}, {}
    for source, target in sorted(edges, key=lambda edge: positions[edge[1]][0] - positions[edge[0]][0]):
        source_column, source_row = positions[source]
        target_column, target_row = positions[target]
        if source_row != target_row or source in straight_out or target in straight_in:
            continue
        y = (source_row - 1) * TRACKS_PER_ROW + CENTER_SLOT
        start_x = (source_column - 1) * TRACKS_PER_COLUMN + 25
        end_x = (target_column - 1) * TRACKS_PER_COLUMN + 1
        for x in range(start_x, end_x + 1):
            if (x, y) in blocked:
                break
        else:
            straight_out[source] = target
            straight_in[target] = source

    sort_key = lambda i: (positions[i][1], positions[i][0], i)
    for tech, (column, row) in positions.items():
        column_start = (column - 1) * TRACKS_PER_COLUMN
        row_start = (row - 1) * TRACKS_PER_ROW
        destinations = sorted(outgoing.get(tech, []), key=sort_key)
        sources = sorted(incoming.get(tech, []), key=sort_key)
        for target, slot in zip(destinations, _port_slots(destinations, straight_out.get(tech))):
            point = (column_start + 25, row_start + slot)
            starts[tech, target] = point
            if len(destinations) == 2 and tech not in straight_out:
                port_offsets[point] = PAIR_OFFSETS[slot]
        for source, slot in zip(sources, _port_slots(sources, straight_in.get(tech))):
            point = (column_start + 1, row_start + slot)
            ends[source, tech] = point
            if len(sources) == 2 and tech not in straight_in:
                port_offsets[point] = PAIR_OFFSETS[slot]
    return starts, ends, blocked, incoming, straight_out, port_offsets


def _find_path(start, end, blocked, reserved, used, corners, last_row, shared_bend_x):
    first = start + (0,)
    queue = [(0, 0, first)]
    costs, parents = {first: 0}, {}
    while queue:
        _, cost, state = heapq.heappop(queue)
        x, y, direction = state
        if (x, y) == end and direction == 0:
            path = []
            while state != first:
                path.append(state[:2])
                state = parents[state]
            path.append(start)
            path.reverse()
            return path
        if cost != costs[state]:
            continue
        for next_x, next_y, axis in ((x + 1, y, 0), (x, y - 1, 1), (x, y + 1, 1)):
            point = (next_x, next_y)
            if (next_x > end[0] or abs(next_y - end[1]) > abs(y - end[1])
                    or not 0 <= next_y <= last_row or point in blocked or point in corners):
                continue
            if point in reserved and point != end:
                continue
            next_state = point + (axis,)
            if (x, y, axis) in used or next_state in used:
                continue
            turn = direction != axis
            if turn and state in used:
                continue
            new_cost = cost + 1 + 5 * turn
            # Prefer two extra bends to crossing an existing arrow.
            if point + (1 - axis,) in used:
                new_cost += 12
            # Favor a common final bend without forcing two routes to overlap.
            if (turn and direction == 1 and y == end[1]
                    and shared_bend_x is not None and x != shared_bend_x):
                new_cost += 1
            if new_cost < costs.get(next_state, 999999):
                costs[next_state] = new_cost
                parents[next_state] = state
                estimate = end[0] - next_x + abs(end[1] - next_y)
                heapq.heappush(queue, (new_cost + estimate, new_cost, next_state))
    return None


def route_prerequisites(positions, edges):
    """Return compact-screen waypoints keyed by (source, target)."""
    starts, ends, blocked, incoming, straight_out, port_offsets = _ports_and_obstacles(positions, edges)
    # Leave an off-center connection to the badge fallback if it cannot bend.
    edges = [edge for edge in edges if starts[edge][1] != ends[edge][1]
             or straight_out.get(edge[0]) == edge[1]]
    reserved = set(starts[edge] for edge in edges) | set(ends[edge] for edge in edges)
    last_row = (max(row for _, row in positions.values()) - 1) * TRACKS_PER_ROW + 6
    seed = 600
    priority = dict.fromkeys(edges, 0)
    best = {}
    best_crossings = None
    complete_attempts = 0
    for attempt in range(120):
        used, corners, routes = set(), set(), {}
        crossings = 0
        # Generate the same tie-breaks in Civ IV's Python and the offline preview.
        tie_breaks = {}
        for edge in edges:
            seed = (1664525 * seed + 1013904223) & 0xFFFFFFFF
            tie_breaks[edge] = seed
        order = sorted(edges, key=lambda edge: (-priority[edge], tie_breaks[edge]))
        for edge in order:
            shared_bend_x = None
            if len(incoming[edge[1]]) > 1:
                shared_bend_x = ends[edge][0] - 1
            path = _find_path(starts[edge], ends[edge], blocked, reserved, used, corners,
                              last_row, shared_bend_x)
            if path is None:
                # Retry with hard-to-place arrows routed before the easier ones.
                priority[edge] += 1
                break
            for a, b in zip(path, path[1:]):
                axis = int(a[0] == b[0])
                if b + (1 - axis,) in used:
                    crossings += 1
                used.add(a + (axis,))
                used.add(b + (axis,))
            turns = [b for a, b, c in zip(path, path[1:], path[2:]) if a[0] != c[0] and a[1] != c[1]]
            corners.update(turns)
            routes[edge] = [(x * TRACK, CARD_TOP + y * TRACK + LAYOUT_UNIT)
                            for x, y in path[:1] + turns + path[-1:]]
        if len(routes) == len(edges):
            if best_crossings is None or crossings < best_crossings:
                best, best_crossings = routes, crossings
            complete_attempts += 1
            if best_crossings == 0 or complete_attempts == 12:
                break
        elif len(routes) > len(best):
            best = routes
    # Keep whole tracks for pathfinding. Bring centered pairs one track apart
    # by moving their end segments together with the adjoining elbows.
    for edge, points in best.items():
        start_offset = port_offsets.get(starts[edge], 0)
        end_offset = port_offsets.get(ends[edge], 0)
        if len(points) < 4 or not (start_offset or end_offset):
            continue
        adjusted = points[:]
        for index, offset in ((0, start_offset), (1, start_offset), (-2, end_offset), (-1, end_offset)):
            x, y = points[index]
            adjusted[index] = (x, y + offset)
        for (x, y), (next_x, next_y) in zip(adjusted, adjusted[1:]):
            if x == next_x and abs(y - next_y) < TILE_SIZE:
                break
        else:
            best[edge] = adjusted
    return best
