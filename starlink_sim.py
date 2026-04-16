import pygame
import random
import math
import time
import heapq
from collections import deque

# --- CONFIGURATION & THEME ---
WIDTH, HEIGHT = 1280, 800
FPS = 60
CLR_BG = (2, 5, 12)
CLR_PANEL = (5, 15, 30, 180)
CLR_CYAN = (0, 255, 255)
CLR_NEON_BLUE = (0, 150, 255)
CLR_GOLD = (255, 215, 0)
CLR_CRIMSON = (255, 50, 80)
CLR_LIME = (50, 255, 120)
CLR_WHITE = (230, 240, 255)

# --- CORE LOGIC ---
class Satellite:
    def __init__(self, id, r):
        self.id = id
        self.phi = random.uniform(0, 2 * math.pi)
        self.theta = random.uniform(0, math.pi)
        self.r = r
        self.update_coords()

    def update_coords(self):
        self.x = self.r * math.sin(self.theta) * math.cos(self.phi)
        self.y = self.r * math.sin(self.theta) * math.sin(self.phi)
        self.z = self.r * math.cos(self.theta)

    def dist_to(self, other):
        return math.sqrt((self.x-other.x)**2 + (self.y-other.y)**2 + (self.z-other.z)**2)

# --- PATHFINDING ---
def run_search(algo_type, start_id, goal_id, satellites, comm_range):
    start_time = time.time()
    expanded = 0
    came_from = {start_id: None}
    
    if algo_type == "BFS":
        queue = deque([start_id])
        visited = {start_id}
        while queue:
            curr_id = queue.popleft()
            expanded += 1
            if curr_id == goal_id: break
            for nxt in satellites:
                if nxt.id not in visited and satellites[curr_id].dist_to(nxt) <= comm_range:
                    visited.add(nxt.id)
                    came_from[nxt.id] = curr_id
                    queue.append(nxt.id)
    else:
        frontier = []
        heapq.heappush(frontier, (0, start_id))
        cost_so_far = {start_id: 0}
        while frontier:
            curr_id = heapq.heappop(frontier)[1]
            expanded += 1
            if curr_id == goal_id: break
            for nxt in satellites:
                d = satellites[curr_id].dist_to(nxt)
                if d <= comm_range and nxt.id != curr_id:
                    new_cost = cost_so_far[curr_id] + d
                    if nxt.id not in cost_so_far or new_cost < cost_so_far[nxt.id]:
                        cost_so_far[nxt.id] = new_cost
                        priority = new_cost + nxt.dist_to(satellites[goal_id])
                        heapq.heappush(frontier, (priority, nxt.id))
                        came_from[nxt.id] = curr_id

    return came_from, expanded, (time.time() - start_time) * 1000

class SpaceDashboard:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("MISSION CONTROL: STARLINK OS v6.0")
        self.clock = pygame.time.Clock()
        
        self.font_ui = pygame.font.SysFont("Courier New", 16)
        self.font_bold = pygame.font.SysFont("Courier New", 22, bold=True)
        self.font_header = pygame.font.SysFont("Impact", 32)

        self.stars = [[random.randint(0, WIDTH), random.randint(0, HEIGHT), random.random()] for _ in range(120)]
        
        self.earth_r = 270
        try:
            self.earth_img = pygame.image.load("earth.png").convert_alpha()
            self.earth_img = pygame.transform.scale(self.earth_img, (self.earth_r*2, self.earth_r*2))
        except: self.earth_img = None

        self.algos = ["A* Search", "BFS"]
        self.algo_idx = 0
        self.num_sats = 68
        self.satellites = [Satellite(i, self.earth_r + 8) for i in range(self.num_sats)]
        
        self.angle_y = 0
        self.angle_x = 0
        self.src_id, self.dst_id = 0, 15
        self.path, self.stats = [], {}
        self.recalculate()

    def recalculate(self):
        res = run_search(self.algos[self.algo_idx], self.src_id, self.dst_id, self.satellites, 185)
        self.path = []
        curr = self.dst_id
        if curr in res[0]:
            while curr is not None:
                self.path.append(curr)
                curr = res[0][curr]
            self.path.reverse()
            if len(self.path) > 0 and self.path[0] != self.src_id: self.path = []
        self.stats = {"nodes": res[1], "time": f"{res[2]:.2f}ms", "status": "SECURED" if self.path else "OFFLINE"}

    def project(self, x, y, z):
        ry = x * math.cos(self.angle_y) - z * math.sin(self.angle_y)
        rz = x * math.sin(self.angle_y) + z * math.cos(self.angle_y)
        rx = ry
        ry_f = y * math.cos(self.angle_x) - rz * math.sin(self.angle_x)
        rz_f = y * math.sin(self.angle_x) + rz * math.cos(self.angle_x)
        
        f = 700 / (700 + rz_f)
        return int(rx * f + (WIDTH//2) + 140), int(ry_f * f + (HEIGHT//2)), rz_f

    def draw_sidebar(self):
        surf = pygame.Surface((340, HEIGHT), pygame.SRCALPHA)
        surf.fill(CLR_PANEL)
        self.screen.blit(surf, (0,0))
        pygame.draw.line(self.screen, CLR_CYAN, (340, 0), (340, HEIGHT), 2)

        header = self.font_header.render("STARLINK COMMAND", True, CLR_CYAN)
        self.screen.blit(header, (30, 40))
        pygame.draw.rect(self.screen, CLR_CYAN, (30, 85, 280, 3))

        y = 130
        labels = [("ALGORITHM", self.algos[self.algo_idx]), 
                  ("DATA NODES", str(self.stats['nodes'])), 
                  ("LATENCY", self.stats['time']), 
                  ("LINK STATUS", self.stats['status'])]
        
        for lbl, val in labels:
            t1 = self.font_ui.render(lbl, True, CLR_NEON_BLUE)
            col = CLR_LIME if val == "SECURED" else (CLR_CRIMSON if val == "OFFLINE" else CLR_WHITE)
            t2 = self.font_bold.render(val, True, col)
            self.screen.blit(t1, (30, y))
            self.screen.blit(t2, (30, y+20))
            y += 65

        pygame.draw.rect(self.screen, (20, 40, 60), (20, HEIGHT-220, 300, 180), border_radius=10)
        y = HEIGHT - 200
        cmds = [("ARROWS", "ROTATE GLOBE"), ("S / D", "SHIFT TARGETS"), ("A", "TOGGLE ALGO")]
        for key, desc in cmds:
            k = self.font_bold.render(key, True, CLR_GOLD)
            d = self.font_ui.render(desc, True, (180, 180, 180))
            self.screen.blit(k, (40, y))
            self.screen.blit(d, (130, y+4))
            y += 45

    def draw_scene(self):
        # Background Stars
        for star in self.stars:
            star[2] += 0.005 if star[2] < 1 else -1
            a = int(max(0, min(255, star[2] * 255)))
            pygame.draw.circle(self.screen, (a, a, a), (int(star[0]), int(star[1])), 1)

        projected = sorted([(s, *self.project(s.x, s.y, s.z)) for s in self.satellites], key=lambda x: x[3], reverse=True)
        
        # 1. Back Satellites
        for s, px, py, pz in projected:
            if pz > 0: self.draw_sat(s, px, py, pz)

        # 2. Earth (No Blue Glow Circle)
        center = (WIDTH//2 + 140, HEIGHT//2)
        if self.earth_img:
            self.screen.blit(self.earth_img, self.earth_img.get_rect(center=center))
        else:
            pygame.draw.circle(self.screen, (5, 10, 30), center, self.earth_r)

        # 3. Path Connection
        if self.path:
            for i in range(len(self.path)-1):
                p1 = self.project(self.satellites[self.path[i]].x, self.satellites[self.path[i]].y, self.satellites[self.path[i]].z)
                p2 = self.project(self.satellites[self.path[i+1]].x, self.satellites[self.path[i+1]].y, self.satellites[self.path[i+1]].z)
                if p1[2] < 50 or p2[2] < 50:
                    pygame.draw.line(self.screen, (0, 80, 200), (p1[0], p1[1]), (p2[0], p2[1]), 5)
                    pygame.draw.line(self.screen, CLR_CYAN, (p1[0], p1[1]), (p2[0], p2[1]), 2)

        # 4. Front Satellites
        for s, px, py, pz in projected:
            if pz <= 0: self.draw_sat(s, px, py, pz)

    def draw_sat(self, s, px, py, pz):
        col = CLR_GOLD
        size = 3
        if s.id == self.src_id: col, size = CLR_CRIMSON, 7
        elif s.id == self.dst_id: col, size = CLR_LIME, 7
        
        alpha = int(max(40, min(255, int(255 * (1 - pz/800)))))
        s_surf = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.circle(s_surf, (*col, 50), (12, 12), size*2)
        pygame.draw.circle(s_surf, (*col, alpha), (12, 12), size)
        self.screen.blit(s_surf, (px-12, py-12))
        
        if pz < 0:
            lbl = self.font_ui.render(str(s.id), True, (200, 200, 200))
            self.screen.blit(lbl, (px+8, py+8))

    def run(self):
        while True:
            self.screen.fill(CLR_BG)
            
            for e in pygame.event.get():
                if e.type == pygame.QUIT: pygame.quit(); return
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_a: 
                        self.algo_idx = (self.algo_idx + 1) % len(self.algos)
                        self.recalculate()
                    if e.key == pygame.K_s: 
                        self.src_id = (self.src_id + 1) % self.num_sats
                        self.recalculate()
                    if e.key == pygame.K_d: 
                        self.dst_id = (self.dst_id + 1) % self.num_sats
                        self.recalculate()

            keys = pygame.key.get_pressed()
            if keys[pygame.K_LEFT]: self.angle_y -= 0.03
            if keys[pygame.K_RIGHT]: self.angle_y += 0.03
            if keys[pygame.K_UP]: self.angle_x -= 0.03
            if keys[pygame.K_DOWN]: self.angle_x += 0.03

            self.draw_scene()
            self.draw_sidebar()

            pygame.display.flip()
            self.clock.tick(FPS)

if __name__ == "__main__":
    SpaceDashboard().run()