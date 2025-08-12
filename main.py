# main.py
import tkinter as tk
import random
import time
from functools import partial

from grid_map_tk import GridMapTk
from a_star import astar
from agent import Agent

# CONFIG
COLS = 20
ROWS = 14
AGENT_COUNT = 3
INITIAL_ITEMS = 10

# the three colors specified
COLOR_1 = "#FBF5DE"
COLOR_2 = "#EAC8A6"
COLOR_3 = "#DC3C22"
OBJECT_COLORS = [COLOR_1, COLOR_2, COLOR_3]

# mapping from color to shelf positions - we'll pick 3 shelf positions spaced across the map
# you can change these coordinates as you like.
DEFAULT_SHELVES = {
    COLOR_1: (1, 1),
    COLOR_2: (COLS - 2, 1),
    COLOR_3: (COLS // 2, ROWS - 2)
}

# UI / simulation globals
root = tk.Tk()
root.title("Warehouse Sorting Demo — A* pickup & delivery")

grid = GridMapTk(root, cols=COLS, rows=ROWS)
grid.pack(side="left", padx=6, pady=6)

control_frame = tk.Frame(root)
control_frame.pack(side="right", fill="y", padx=6, pady=6)

# simulation state
agents = []
delivered_counts = {COLOR_1: 0, COLOR_2: 0, COLOR_3: 0}
running = False
speed_ms = tk.IntVar(value=120)

def random_empty_cell():
    for _ in range(200):
        x = random.randint(0, COLS-1)
        y = random.randint(0, ROWS-1)
        if (x,y) in grid.obstacles: continue
        if (x,y) in grid.items: continue
        if (x,y) in grid.shelves: continue
        return (x,y)
    return None

def spawn_random_items(n=1):
    spawned = 0
    for _ in range(n):
        pos = random_empty_cell()
        if not pos:
            break
        color = random.choice(OBJECT_COLORS)
        grid.add_item(pos[0], pos[1], color)
        spawned += 1
    status_lbl.config(text=f"Spawned {spawned} items.")
    stats_update()

def place_default_shelves():
    grid.shelves.clear()
    for color, pos in DEFAULT_SHELVES.items():
        grid.add_shelf(pos[0], pos[1], color)

def create_agents(count=AGENT_COUNT):
    # place agents at random free positions (not on shelves/items/obstacles)
    agents.clear()
    # remove old visuals
    for aid in list(grid.agent_shapes.keys()):
        grid.remove_agent(aid)
    for i in range(count):
        pos = random_empty_cell()
        if not pos:
            pos = (0, 0)
        ag = Agent(i, pos, COLS, ROWS)
        agents.append(ag)
        grid.spawn_agent(ag.id, ag.pos, color="#00aacc")
    status_lbl.config(text=f"Created {len(agents)} agents.")
    stats_update()

def clear_all():
    grid.clear_all()
    place_default_shelves()
    create_agents(AGENT_COUNT)
    delivered_counts[COLOR_1] = delivered_counts[COLOR_2] = delivered_counts[COLOR_3] = 0
    status_lbl.config(text="Cleared map and reset.")
    stats_update()

def neighbors_for_assignment(pos):
    # used to compute nearest by trying astar; but not needed separately
    pass

def find_nearest_unclaimed_item(agent):
    """
    For given agent, search all items that are not claimed, compute A* path length.
    Return tuple (item_pos, path) for nearest — path is full path (list) from agent.pos -> item_pos.
    If none found, return (None, []).
    """
    best = None
    best_path = []
    obstacles = set(grid.obstacles)
    # disallow other agents' current positions to reduce collisions (optional)
    other_positions = set(a.pos for a in agents if a.id != agent.id)
    for (item_pos, info) in grid.items.items():
        if info.get("claimed"):
            continue
        # compute path
        path = astar(agent.pos, item_pos, COLS, ROWS, obstacles, disallow_positions=other_positions)
        if path:
            if best is None or len(path) < len(best_path):
                best = item_pos
                best_path = path
    return best, best_path

def step_simulation_once():
    """
    One simulation step (non-blocking). For each agent:
    - if idle: find nearest unclaimed item, claim it, plan path
    - if to_item: step along path; if arrives, pick item and plan to shelf
    - if to_shelf: step along path; if arrives, drop and update delivered counts
    """
    obstacles = set(grid.obstacles)
    # mark current agent positions as disallowed so A* avoids stepping into agents (simple local avoidance)
    agent_positions = set(a.pos for a in agents)

    for agent in agents:
        if agent.state == "idle":
            # find nearest unclaimed item
            item_pos, path = find_nearest_unclaimed_item(agent)
            if item_pos and path:
                # claim item
                grid.items[item_pos]["claimed"] = True
                agent.target = item_pos
                agent.path = path
                agent.state = "to_item"
                # debug: color agent turquoise
                grid.spawn_agent(agent.id, agent.pos, color="#00aacc")
        elif agent.state == "to_item":
            # if path empty but already at item, handle pick
            if not agent.path and agent.pos == agent.target:
                # pick up
                info = grid.items.get(agent.pos)
                if info:
                    color = info["color"]
                    # remove item from map visuals, but we keep its color in agent.carry_color
                    grid.remove_item(agent.pos[0], agent.pos[1])
                    agent.carry_color = color
                    # plan path to corresponding shelf for that color
                    shelf_pos = None
                    for s_pos, s_color in grid.shelves.items():
                        if s_color == color:
                            shelf_pos = s_pos
                            break
                    if shelf_pos:
                        # plan path
                        agent.path = astar(agent.pos, shelf_pos, COLS, ROWS, set(grid.obstacles), disallow_positions=set(a.pos for a in agents if a.id != agent.id))
                        agent.target = shelf_pos
                        agent.state = "to_shelf"
                        # change agent visual to carrying color indicator
                        grid.move_agent(agent.id, agent.pos, carry_color=agent.carry_color)
                    else:
                        # no shelf found for color (shouldn't happen)
                        agent.state = "idle"
                        agent.carry_color = None
                else:
                    # item not found (maybe another agent took it) -> idle
                    agent.state = "idle"
                    agent.carry_color = None
            else:
                # follow one step
                if agent.path:
                    next_pos = agent.path.pop(0)
                    agent.pos = next_pos
                    grid.move_agent(agent.id, agent.pos, carry_color=None)
                else:
                    # path exhausted but not at target: try replanning
                    agent.state = "idle"
        elif agent.state == "to_shelf":
            if not agent.path and agent.pos == agent.target:
                # arrived at shelf -> drop
                color = agent.carry_color
                delivered_counts[color] += 1
                agent.carry_color = None
                agent.state = "idle"
                agent.target = None
                # visually mark small dot on shelf to indicate stored items
                # (we draw a small circle inside shelf cell)
                sx, sy = agent.pos
                cs = grid.cell
                pad = cs * 0.28
                # draw tiny square to represent stored item (no backing storage model here)
                grid.create_rectangle(sx*cs+pad, sy*cs+pad, (sx+1)*cs-pad, (sy+1)*cs-pad, fill=color, outline="")
                # agent returns to idle visuals
                grid.move_agent(agent.id, agent.pos, carry_color=None)
            else:
                if agent.path:
                    next_pos = agent.path.pop(0)
                    agent.pos = next_pos
                    grid.move_agent(agent.id, agent.pos, carry_color=agent.carry_color)
                else:
                    # attempt replan
                    if agent.target:
                        agent.path = astar(agent.pos, agent.target, COLS, ROWS, set(grid.obstacles), disallow_positions=set(a.pos for a in agents if a.id != agent.id))
                        if not agent.path:
                            # cannot reach -> drop claim and idle
                            agent.state = "idle"
                            agent.carry_color = None
    stats_update()

def run_loop():
    global running
    if not running:
        return
    # one step
    step_simulation_once()
    grid.update()  # ensure drawing updates
    root.after(speed_ms.get(), run_loop)

# UI callbacks
def start_sim():
    global running
    if running:
        return
    running = True
    status_lbl.config(text="Running...")
    run_loop()

def pause_sim():
    global running
    running = False
    status_lbl.config(text="Paused.")

def add_items_btn():
    spawn_random_items(1)

def spawn_random_items(n=1):
    spawned = 0
    for _ in range(n):
        pos = random_empty_cell_location()
        if not pos:
            break
        color = random.choice(OBJECT_COLORS)
        grid.add_item(pos[0], pos[1], color)
        spawned += 1
    status_lbl.config(text=f"Spawned {spawned} items.")
    stats_update()

def random_empty_cell_location():
    tries = 0
    while tries < 400:
        x = random.randint(0, COLS-1)
        y = random.randint(0, ROWS-1)
        if (x,y) in grid.obstacles: 
            tries += 1; continue
        if (x,y) in grid.shelves: 
            tries += 1; continue
        if (x,y) in grid.items: 
            tries += 1; continue
        # avoid placing on agent
        if any(a.pos == (x,y) for a in agents):
            tries += 1; continue
        return (x,y)
    return None

def add_random_obstacles(n=8):
    added = 0
    for _ in range(n):
        pos = (random.randint(0,COLS-1), random.randint(0,ROWS-1))
        if pos in grid.obstacles or pos in grid.items or pos in grid.shelves:
            continue
        grid.add_obstacle(pos[0], pos[1])
        added += 1
    status_lbl.config(text=f"Added {added} obstacles.")

def stats_update():
    text = f"Delivered — cream: {delivered_counts[COLOR_1]}   brown: {delivered_counts[COLOR_2]}   red: {delivered_counts[COLOR_3]}   Items remaining: {len(grid.items)}"
    stats_lbl.config(text=text)

# build UI controls
tk.Label(control_frame, text="Warehouse Controls", font=("Helvetica", 12, "bold")).pack(pady=6)
tk.Button(control_frame, text="Spawn 1 Item", command=partial(spawn_random_items, 1)).pack(fill="x", pady=3)
tk.Button(control_frame, text="Spawn 5 Items", command=partial(spawn_random_items, 5)).pack(fill="x", pady=3)
tk.Button(control_frame, text="Add random obstacles", command=lambda: add_random_obstacles(10)).pack(fill="x", pady=3)
tk.Button(control_frame, text="Clear & Reset", command=clear_all).pack(fill="x", pady=3)

tk.Label(control_frame, text="Speed (ms per step)").pack(pady=(12,0))
speed_slider = tk.Scale(control_frame, from_=40, to=600, orient="horizontal", variable=speed_ms, length=200)
speed_slider.pack()

tk.Button(control_frame, text="Start", command=start_sim, bg="#4CAF50", fg="white").pack(fill="x", pady=(12,3))
tk.Button(control_frame, text="Pause", command=pause_sim, bg="#f44336", fg="white").pack(fill="x", pady=3)
tk.Button(control_frame, text="Spawn default items", command=lambda: spawn_random_items(INITIAL_ITEMS)).pack(fill="x", pady=6)

status_lbl = tk.Label(control_frame, text="Ready", anchor="w")
status_lbl.pack(fill="x", pady=(10,0))
stats_lbl = tk.Label(control_frame, text="", anchor="w")
stats_lbl.pack(fill="x", pady=(4,0))

# initialize world
place_default_shelves()
create_agents(AGENT_COUNT)
spawn_random_items(INITIAL_ITEMS)
stats_update()

# run app
root.mainloop()
