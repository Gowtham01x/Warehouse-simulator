# agent.py
from a_star import astar
import random

class Agent:
    def __init__(self, agent_id, start_pos, cols, rows):
        self.id = agent_id
        self.pos = start_pos   # (x,y)
        self.cols = cols
        self.rows = rows
        self.state = "idle"    # "idle", "to_item", "to_shelf"
        self.target = None     # position (x,y) of item or shelf
        self.path = []         # list of positions to follow (first step is immediate neighbor)
        self.carry_color = None  # hex when carrying

    def plan_path_to(self, goal, obstacles_set, disallow=set()):
        """Compute path using A*; sets self.path (list)"""
        self.path = astar(self.pos, goal, self.cols, self.rows, obstacles_set, disallow_positions=disallow)
        return self.path

    def step_along_path(self):
        """Move one step along the planned path (if any). Returns new pos."""
        if self.path:
            self.pos = self.path.pop(0)
        return self.pos

    def is_idle(self):
        return self.state == "idle"
