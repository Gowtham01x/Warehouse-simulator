# grid_map_tk.py
import tkinter as tk

class GridMapTk(tk.Canvas):
    """
    Grid drawing & simple helpers. Coordinates use (x, y) where
    x = column [0..cols-1], y = row [0..rows-1].
    """

    def __init__(self, master, cols, rows, margin_ratio=0.9, max_cell=64, bg="white", **kwargs):
        self.cols = cols
        self.rows = rows
        self.master = master

        screen_w = master.winfo_screenwidth()
        screen_h = master.winfo_screenheight()
        avail_w = int(screen_w * margin_ratio)
        avail_h = int(screen_h * margin_ratio) - 120

        cell_w = max(8, avail_w // self.cols)
        cell_h = max(8, avail_h // self.rows)
        self.cell = min(cell_w, cell_h, max_cell)

        width = self.cols * self.cell
        height = self.rows * self.cell
        super().__init__(master, width=width, height=height, bg=bg, **kwargs)

        # Visual state holders
        self.obstacles = set()   # set of (x,y)
        self.items = {}          # (x,y) -> {"color": hex, "claimed": bool}
        self.shelves = {}        # (x,y) -> color hex
        self.agent_shapes = {}   # agent_id -> canvas id
        self.item_shapes = {}    # (x,y) -> canvas id (for easy removal)
        self.shelf_shapes = {}   # (x,y) -> canvas id(s) (we may draw label)

        # draw base grid
        self.draw_grid()

    def draw_grid(self):
        """Draws the entire grid background and overlays obstacles, shelves, items."""
        self.delete("all")
        cs = self.cell
        # background cells
        for y in range(self.rows):
            for x in range(self.cols):
                x1 = x * cs
                y1 = y * cs
                x2 = x1 + cs
                y2 = y1 + cs
                self.create_rectangle(x1, y1, x2, y2, fill="white", outline="#cccccc")

        # obstacles
        for (x, y) in self.obstacles:
            self._draw_obstacle(x, y)

        # shelves (draw before items so items appear above)
        for (x, y), color in self.shelves.items():
            self._draw_shelf(x, y, color)

        # items
        for (x, y), info in list(self.items.items()):
            self._draw_item(x, y, info["color"])

        # bring agents on top if any
        for aid, shape in self.agent_shapes.items():
            self.tag_raise(shape)

    # drawing primitives
    def _draw_obstacle(self, x, y):
        cs = self.cell
        self.create_rectangle(x*cs, y*cs, (x+1)*cs, (y+1)*cs, fill="#2b2b2b", outline="#111111")

    def _draw_shelf(self, x, y, color):
        cs = self.cell
        # shelf rectangle with colored border
        self.create_rectangle(x*cs+2, y*cs+2, (x+1)*cs-2, (y+1)*cs-2, fill="#f5f5f5", outline=color, width=3)
        # small indicator dot in corner
        r = cs * 0.16
        cx = (x+0.82)*cs
        cy = (y+0.18)*cs
        sid = self.create_oval(cx-r, cy-r, cx+r, cy+r, fill=color, outline="")
        self.shelf_shapes[(x,y)] = sid

    def _draw_item(self, x, y, color):
        cs = self.cell
        pad = cs * 0.18
        oid = self.create_oval(x*cs + pad, y*cs + pad, (x+1)*cs - pad, (y+1)*cs - pad, fill=color, outline="#333333")
        self.item_shapes[(x,y)] = oid
        return oid

    def add_obstacle(self, x, y):
        if 0 <= x < self.cols and 0 <= y < self.rows:
            self.obstacles.add((x,y))
            self._draw_obstacle(x, y)

    def remove_obstacle(self, x, y):
        if (x,y) in self.obstacles:
            self.obstacles.remove((x,y))
            self.draw_grid()

    def add_item(self, x, y, color):
        if (x,y) in self.obstacles or (x,y) in self.shelves or (x,y) in self.items:
            return False
        self.items[(x,y)] = {"color": color, "claimed": False}
        self._draw_item(x, y, color)
        return True

    def remove_item(self, x, y):
        if (x,y) in self.items:
            self.items.pop((x,y), None)
            if (x,y) in self.item_shapes:
                try:
                    self.delete(self.item_shapes[(x,y)])
                except Exception:
                    pass
                self.item_shapes.pop((x,y), None)
            return True
        return False

    def add_shelf(self, x, y, color):
        # shelf occupies single cell
        if (x,y) in self.obstacles:
            return False
        self.shelves[(x,y)] = color
        self._draw_shelf(x, y, color)
        return True

    # agent shape helpers
    def spawn_agent(self, agent_id, pos, color="#00bcd4"):
        """Create an agent shape (rectangle) at pos = (x,y)"""
        x, y = pos
        cs = self.cell
        pad = cs * 0.12
        x1 = x*cs + pad; y1 = y*cs + pad
        x2 = (x+1)*cs - pad; y2 = (y+1)*cs - pad
        if agent_id in self.agent_shapes:
            self.coords(self.agent_shapes[agent_id], x1, y1, x2, y2)
            self.itemconfigure(self.agent_shapes[agent_id], fill=color)
            return self.agent_shapes[agent_id]
        else:
            aid = self.create_rectangle(x1, y1, x2, y2, fill=color, outline="#003344")
            self.agent_shapes[agent_id] = aid
            return aid

    def move_agent(self, agent_id, pos, carry_color=None):
        """Move an existing agent shape to pos; optionally overlay a little box of carry_color"""
        if agent_id not in self.agent_shapes:
            return
        x, y = pos
        cs = self.cell
        pad = cs * 0.12
        x1 = x*cs + pad; y1 = y*cs + pad
        x2 = (x+1)*cs - pad; y2 = (y+1)*cs - pad
        self.coords(self.agent_shapes[agent_id], x1, y1, x2, y2)
        # add small carry indicator if carrying
        tag = f"carry_{agent_id}"
        # remove old indicator
        self.delete(tag)
        if carry_color:
            r = cs * 0.22
            cx = (x + 0.5) * cs + r*0.25
            cy = (y + 0.5) * cs - r*0.25
            self.create_rectangle(cx-r, cy-r, cx+r, cy+r, fill=carry_color, outline="#222222", tags=tag)
        self.tag_raise(self.agent_shapes[agent_id])

    def remove_agent(self, agent_id):
        if agent_id in self.agent_shapes:
            try:
                self.delete(self.agent_shapes[agent_id])
            except Exception:
                pass
            self.agent_shapes.pop(agent_id, None)
            self.delete(f"carry_{agent_id}")

    # utility
    def in_bounds(self, pos):
        x, y = pos
        return 0 <= x < self.cols and 0 <= y < self.rows

    def is_occupied(self, pos):
        x, y = pos
        if (x,y) in self.obstacles:
            return True
        return False

    def clear_all(self):
        self.obstacles.clear()
        self.items.clear()
        self.shelves.clear()
        self.agent_shapes.clear()
        self.item_shapes.clear()
        self.shelf_shapes.clear()
        self.draw_grid()
