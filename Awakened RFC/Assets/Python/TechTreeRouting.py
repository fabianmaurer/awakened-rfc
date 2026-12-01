"""Orthogonal routes for the visible prerequisite arrows in the tech chooser."""

import heapq


LAYOUT_UNIT = 3
TRACK = 3 * LAYOUT_UNIT
ROW_HEIGHT = 12 * LAYOUT_UNIT
TILE_SIZE = 2 * LAYOUT_UNIT
CARD_TOP = -1
COMPACT_CARD_HEIGHT = 20 * LAYOUT_UNIT
FULL_CARD_HEIGHT = 22 * LAYOUT_UNIT
TRACKS_PER_ROW = ROW_HEIGHT // TRACK
TRACKS_PER_COLUMN = 28


def scale_track_y(y, row_height, card_height):
    """Keep the same ports within each row as the space between rows changes."""
    row, offset = divmod(y - CARD_TOP, ROW_HEIGHT)
    return CARD_TOP + row * row_height + offset + (card_height - COMPACT_CARD_HEIGHT) // 2


def _ports_and_obstacles(positions, edges):
    incoming, outgoing = {}, {}
    for source, target in edges:
        outgoing.setdefault(source, []).append(target)
        incoming.setdefault(target, []).append(source)
    starts, ends, blocked = {}, {}, set()
    for tech, (column, row) in positions.items():
        column_start = (column - 1) * TRACKS_PER_COLUMN
        row_start = (row - 1) * TRACKS_PER_ROW
        sort_key = lambda i: (positions[i][1], positions[i][0], i)
        destinations = sorted(outgoing.get(tech, []), key=sort_key)
        sources = sorted(incoming.get(tech, []), key=sort_key)
        for offset, target in enumerate(destinations):
            slot = 2 + offset
            if len(destinations) == 1:
                slot = 3
            starts[tech, target] = (column_start + 25, row_start + slot)
        for offset, source in enumerate(sources):
            slot = 2 + offset
            if len(sources) == 1:
                slot = 3
            ends[source, tech] = (column_start + 1, row_start + slot)
        # A compact card occupies x=24..219, y=-1..59 relative to its cell.
        # The track halfway between cards two rows apart has 6px clearance
        # to each edge, leaving 3px on either side of the drawn line.
        for x in range(column_start + 2, column_start + 25):
            for y in range(row_start, row_start + 7):
                blocked.add((x, y))
    return starts, ends, blocked


def _find_path(start, end, blocked, reserved, used, corners, last_row):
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
            if new_cost < costs.get(next_state, 999999):
                costs[next_state] = new_cost
                parents[next_state] = state
                estimate = end[0] - next_x + abs(end[1] - next_y)
                heapq.heappush(queue, (new_cost + estimate, new_cost, next_state))
    return None


def route_prerequisites(positions, edges):
    """Return compact-screen waypoints keyed by (source, target)."""
    starts, ends, blocked = _ports_and_obstacles(positions, edges)
    reserved = set(starts.values()) | set(ends.values())
    last_row = (max(row for _, row in positions.values()) - 1) * TRACKS_PER_ROW + 6
    seed = 600
    priority = dict.fromkeys(edges, 0)
    best = {}
    for attempt in range(120):
        used, corners, routes = set(), set(), {}
        # Generate the same tie-breaks in Civ IV's Python and the offline preview.
        tie_breaks = {}
        for edge in edges:
            seed = (1664525 * seed + 1013904223) & 0xFFFFFFFF
            tie_breaks[edge] = seed
        order = sorted(edges, key=lambda edge: (-priority[edge], tie_breaks[edge]))
        for edge in order:
            path = _find_path(starts[edge], ends[edge], blocked, reserved, used, corners, last_row)
            if path is None:
                # Retry with hard-to-place arrows routed before the easier ones.
                priority[edge] += 1
                break
            for a, b in zip(path, path[1:]):
                axis = int(a[0] == b[0])
                used.add(a + (axis,))
                used.add(b + (axis,))
            turns = [b for a, b, c in zip(path, path[1:], path[2:]) if a[0] != c[0] and a[1] != c[1]]
            corners.update(turns)
            routes[edge] = [(x * TRACK, CARD_TOP + y * TRACK + LAYOUT_UNIT)
                            for x, y in path[:1] + turns + path[-1:]]
        if len(routes) == len(edges):
            return routes
        if len(routes) > len(best):
            best = routes
    return best
