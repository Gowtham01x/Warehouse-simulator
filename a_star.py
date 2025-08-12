# a_star.py
from heapq import heappush, heappop

def manhattan(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])

def astar(start, goal, cols, rows, obstacles_set, disallow_positions=set()):
    """
    A* for grid with 4-neighbors. Returns full path including goal, excluding start.
    - start, goal as (x,y)
    - obstacles_set: set of (x,y) treated as blocked
    - disallow_positions: positions to treat as blocked for planning (e.g., other agents positions)
    Returns list of positions from start->...->goal (first step is neighbor of start). If no path, returns [].
    """
    if start == goal:
        return []

    def neighbors(pos):
        x, y = pos
        for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
            nx, ny = x+dx, y+dy
            if 0 <= nx < cols and 0 <= ny < rows:
                if (nx, ny) in obstacles_set:
                    continue
                if (nx, ny) in disallow_positions:
                    continue
                yield (nx, ny)

    open_heap = []
    heappush(open_heap, (manhattan(start, goal), 0, start))
    came = {}
    gscore = {start: 0}
    closed = set()

    while open_heap:
        f, g, current = heappop(open_heap)
        if current == goal:
            # reconstruct: from goal back to start (excluding start)
            path = []
            cur = current
            while cur in came:
                path.append(cur)
                cur = came[cur]
            path.reverse()
            return path
        closed.add(current)
        for nb in neighbors(current):
            if nb in closed:
                continue
            tentative_g = gscore[current] + 1
            if tentative_g < gscore.get(nb, float('inf')):
                came[nb] = current
                gscore[nb] = tentative_g
                heappush(open_heap, (tentative_g + manhattan(nb, goal), tentative_g, nb))
    return []
