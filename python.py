import pygame, sys, random, heapq, math
from dataclasses import dataclass
import time
from enum import Enum
from collections import defaultdict
print("Hi! welcome to the ultimate battle simulator!")

# Initialize pygame mixer for sound
pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)

SIDEBAR_WIDTH = 400  
LOG_WIDTH = 320

# Enhanced colors
TEAM_A_COLOR = (80, 180, 255)   # blue
TEAM_B_COLOR = (255, 100, 100)  # red
TEAM_C_COLOR = (255, 225, 60)   # yellow
OBSTACLE_COLOR = (50, 100, 50)  # green
WEAK_BARRIER_COLOR = (200, 170, 120)  #light brown
STRONG_BARRIER_COLOR = (120, 90, 60)   #dark brown
METAL_BARRIER_COLOR = (140, 140, 150)  # Grey metal
ORANGE_BARRIER_COLOR = (255, 140, 60)  # Orange 
TEAL_BARRIER_COLOR = (60, 200, 180)    # Teal 
GRID_LIGHT = (140, 220, 140)    # light green
GRID_DARK = (120, 200, 120)     # dark green
BG = (15, 15, 20)               # lighter background
TEXT = (230, 230, 230)
HILIGHT = (255, 255, 100)       # Softer yellow
HP_TEXT = (255, 255, 255)       # White 
LOG_BG = (35, 35, 40)
SIDEBAR_BG = (40, 40, 45)
BOX_COLOR = (50, 50, 60)        # Box background color
BOX_BORDER = (80, 80, 90)       # Box border color

# Control point colors
CONTROL_POINT_NEUTRAL = (150, 150, 150, 100)
CONTROL_POINT_A = (*TEAM_A_COLOR[:3], 100)
CONTROL_POINT_B = (*TEAM_B_COLOR[:3], 100)
CONTROL_POINT_C = (*TEAM_C_COLOR[:3], 100)
CONTROL_FLASH = (255, 255, 255, 150)  # Flashing effect 

# Terrain colors
TERRAIN_COLORS = {
    "normal": None,
    "rough": (139, 115, 85, 120),      # Brownish 
    "swamp": (70, 130, 80, 150),       # Greenish 
    "high_ground": (200, 180, 140, 80), # Light brown 
    "mud": (101, 67, 33, 180),         # Dark brown 
}

# Terrain effects
TERRAIN_EFFECTS = {
    "rough": {"spd": -1},
    "swamp": {"spd": -2, "atk": -1},
    "high_ground": {"rng": +1},
    "mud": {"spd": -1, "atk": -5, "rng": -1, "arm": -5},
}

# Color coding for battle log
LOG_COLORS = {
    "damage": (255, 120, 120),
    "heal": (120, 255, 120),
    "spawn": (255, 220, 80),
    "death": (200, 80, 200),
    "move": (120, 220, 255),
    "ability": (255, 180, 80),
    "turn": (255, 255, 220),
    "info": (220, 220, 220),
    "obstacle": (170, 240, 170),
    "label": (255, 255, 120),
    "delete": (240, 140, 140),
    "barrier_damage": (255, 200, 120),
    "barrier_destroy": (220, 120, 120),
    "barrier_thorns": (255, 100, 60),    
    "barrier_heal": (60, 255, 180),      
    "buff": (255, 140, 255),             
    "ai": (180, 220, 255),               
    "terrain": (180, 220, 180),         
    "control": (255, 220, 120),         
}

# AI Behavior Enum
class AIBehavior(Enum):
    DEFAULT = "Default"        # Standard behavior - attack nearest enemy
    AGGRESSIVE = "Aggressive"  # Prioritize attacking over everything
    DEFENSIVE = "Defensive"    # Stay near allies, avoid damage
    SUPPORT = "Support"        # Stay near allies, focus on healing/support
    CAPTURE = "Capture"        # Prioritize capturing control points

@dataclass
class Unit:
    id: int
    team: str
    x: int
    y: int
    hp: int
    max_hp: int
    atk: int
    rng: int
    spd: int
    arm: int
    name: str
    value: int = 0 
    alive: bool = True
    label: str = ""
    cooldown: int = 0
    fx: float = 0.0
    fy: float = 0.0
    last_hit: int = 0  # For hit animation
    attack_multiplier: float = 1.0  # For buff effects
    is_buffed: bool = False  # Track if unit is currently buffed
    ai_behavior: AIBehavior = AIBehavior.DEFAULT  # Unit's AI behavior
    individual_behavior: AIBehavior = None  # Individual override, None means use team default
    terrain_modifiers: dict = None  # Store terrain effects applied to this unit
    target_x: float = None   
    target_y: float = None
    
    def __post_init__(self):
        if self.terrain_modifiers is None:
            self.terrain_modifiers = {"spd": 0, "atk": 0, "rng": 0, "arm": 0}
        self.target_x = float(self.x)
        self.target_y = float(self.y)
    
    def is_alive(self):
        """Unified death check"""
        return self.alive and self.hp > 0

@dataclass
class Barrier:
    x: int
    y: int
    hp: int
    max_hp: int
    barrier_type: str  # "weak", "strong", "metal", "orange", "healing", or "indestructible"
    active: bool = True  # For healing barrier

@dataclass
class ControlPoint:
    x: int
    y: int
    radius: int = 5
    controlling_team: str = None  
    capture_progress: dict = None 
    last_flash: int = 0
    
    def __post_init__(self):
        if self.capture_progress is None:
            self.capture_progress = {'A': 0, 'B': 0, 'C': 0}

# FIXED: Changed "Nil." to 0 for Turret and Skeleton
UNIT_VALUES = {
    1: 1,    # Warrior
    2: 2,    # Archer
    3: 3,    # Mage
    4: 3,    # Tank 
    5: 2,    # Healer
    6: 4,    # Assassin
    7: 4,    # Paladin
    8: 5,    # Berserker 
    9: 4,    # Bomber
    10: 4,   # Druid 
    11: 15,  # Boss
    12: 4,   # Engineer 
    13: 4,   # Priestess
    14: 5,   # Monk 
    15: 4,   # Necromancer 
    16: 5,   # Rogue 
    17: 5,   # Knighte
    18: 5,   # Samurai 
    19: 6,   # Sorcerer 
    20: 8,   # Sniper 
    21: 25,  # SUPER TANK 
    22: 8,   # BRUTE 
    23: 0,   # Turret (spawned unit)
    24: 0,   # Skeleton (spawned unit)
    25: 5,   # Golem
    26: 5,   # Tempest
    27: 4,   # Statue
    28: 6,   # Wyvern
    29: 4,   # Cyborg
    30: 8,   # Warden
    31: 5,   # Phoenix
    32: 6,   # Warlock
    33: 4,   # Lancer
    34: 5,   # Griffin
}

# ENHANCED STATS for underpowered units
UNIT_TYPES = {
    1: {"name":"Warrior","hp":120,"atk":15,"rng":1,"spd":2,"arm":5},
    2: {"name":"Archer","hp":100,"atk":15,"rng":5,"spd":2,"arm":2},
    3: {"name":"Mage","hp":100,"atk":20,"rng":4,"spd":2,"arm":1},
    4: {"name":"Tank","hp":200,"atk":10,"rng":1,"spd":1,"arm":12},
    5: {"name":"Healer","hp":90,"atk":0,"rng":3,"spd":2,"arm":3},
    6: {"name":"Assassin","hp":80,"atk":35,"rng":2,"spd":6,"arm":3},
    7: {"name":"Paladin","hp":160,"atk":18,"rng":1,"spd":2,"arm":8},
    8: {"name":"Berserker","hp":150,"atk":24,"rng":1,"spd":4,"arm":5},
    9: {"name":"Bomber","hp":120,"atk":20,"rng":2,"spd":2,"arm":2},
    10:{"name":"Druid","hp":120,"atk":16,"rng":3,"spd":2,"arm":4},
    11:{"name":"Boss","hp":400,"atk":30,"rng":2,"spd":2,"arm":10},
    12:{"name":"Engineer","hp":150,"atk":15,"rng":2,"spd":2,"arm":8},
    13:{"name":"Priestess","hp":120,"atk":15,"rng":3,"spd":2,"arm":5},
    14:{"name":"Monk","hp":120,"atk":15,"rng":2,"spd":3,"arm":6},
    15:{"name":"Necromancer","hp":150,"atk":20,"rng":4,"spd":2,"arm":3},
    16:{"name":"Rogue","hp":100,"atk":25,"rng":2,"spd":4,"arm":4},
    17:{"name":"Knight","hp":180,"atk":20,"rng":1,"spd":2,"arm":10},
    18:{"name":"Samurai","hp":150,"atk":24,"rng":1,"spd":3,"arm":8},
    19:{"name":"Sorcerer","hp":100,"atk":30,"rng":3,"spd":2,"arm":1},
    20:{"name":"Sniper","hp":80,"atk":30,"rng":7,"spd":1,"arm":4},
    21:{"name":"SUPER TANK","hp":500,"atk":40,"rng":2,"spd":1,"arm":12},
    22:{"name":"BRUTE","hp":200,"atk":25,"rng":1,"spd":2,"arm":8},
    23:{"name":"Turret","hp":50,"atk":15,"rng":4,"spd":0,"arm":2},
    24:{"name":"Skeleton","hp":40,"atk":20,"rng":2,"spd":3,"arm":2},
    25:{"name":"Golem","hp":200,"atk":18,"rng":1,"spd":1,"arm":8},
    26:{"name":"Tempest","hp":160,"atk":24,"rng":1,"spd":2,"arm":8},
    27:{"name":"Statue","hp":650,"atk":1,"rng":4,"spd":0,"arm":12},
    28:{"name":"Wyvern","hp":140,"atk":21,"rng":2,"spd":2,"arm":5},
    29:{"name":"Cyborg","hp":150,"atk":27,"rng":2,"spd":2,"arm":5},
    30:{"name":"Warden","hp":240,"atk":30,"rng":1,"spd":1,"arm":10},
    31:{"name":"Phoenix","hp":100,"atk":16,"rng":3,"spd":5,"arm":4},
    32:{"name":"Warlock","hp":120,"atk":25,"rng":1,"spd":3,"arm":8},
    33:{"name":"Lancer","hp":80,"atk":35,"rng":2,"spd":2,"arm":4},
    34:{"name":"Griffin","hp":200,"atk":24,"rng":1,"spd":2,"arm":6},
}
HEALER_NAMES = {"Healer","Priestess","Monk","Druid"}

class SpatialHash:
    """Spatial partitioning for performance optimization"""
    def __init__(self, cell_size=32):
        self.cell_size = cell_size
        self.grid = defaultdict(list)
        
    def clear(self):
        self.grid.clear()
        
    def add(self, x, y, obj):
        cell_x = int(x // self.cell_size)
        cell_y = int(y // self.cell_size)
        self.grid[(cell_x, cell_y)].append(obj)
        
    def remove(self, x, y, obj):
        cell_x = int(x // self.cell_size)
        cell_y = int(y // self.cell_size)
        if (cell_x, cell_y) in self.grid:
            try:
                self.grid[(cell_x, cell_y)].remove(obj)
            except ValueError:
                pass
                
    def get_nearby(self, x, y, radius):
        """Get objects within radius of (x, y)"""
        results = []
        cell_radius = int(math.ceil(radius / self.cell_size))
        cell_x = int(x // self.cell_size)
        cell_y = int(y // self.cell_size)
        
        for dx in range(-cell_radius, cell_radius + 1):
            for dy in range(-cell_radius, cell_radius + 1):
                cell_key = (cell_x + dx, cell_y + dy)
                if cell_key in self.grid:
                    results.extend(self.grid[cell_key])
        return results

class BattleSim:
    def __init__(self):
        pygame.init()
        # fullscreen
        self.screen_info = pygame.display.Info()
        self.fullscreen_width = self.screen_info.current_w
        self.fullscreen_height = self.screen_info.current_h
        
        # default grid size
        self.ROWS = 24
        self.COLS = 24
        self.CELL = 32  # recalculatable
        
        # Grid positioning variables
        self.grid_x = 0
        self.grid_y = 0
        self.grid_width = 0
        self.grid_height = 0
        
        # Track if we're in fullscreen mode
        self.is_fullscreen = True
        
        # Create fullscreen window
        self.screen = pygame.display.set_mode((self.fullscreen_width, self.fullscreen_height), pygame.FULLSCREEN)
        pygame.display.set_caption("Grid Battle Simulator - Enhanced")
        
        # Recalculate cell size and grid position
        self.adjust_cell_size()
        
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont('Arial', 16)
        self.font_big = pygame.font.SysFont('Arial', 22, bold=True)
        self.font_small = pygame.font.SysFont('Arial', 14)
        
        # Terrain layer
        self.terrain = {}  # (x, y) -> terrain_type
        
        # Terrain painting mode
        self.terrain_painting = False
        self.current_terrain_type = "rough"
        self.paint_radius = 1
        
        # Control points
        self.control_points = []
        self.control_point_placing = False
        
        # Performance optimizations
        self.spatial_hash = SpatialHash(cell_size=self.CELL)
        self.unit_positions = {}  # Fast lookup by position
        self.path_cache = {}
        self.last_optimization_time = 0
        
        # Sound effects
        self.sounds = {}
        self.bg_music = None
        self.load_sounds()
        
        self.reset_battlefield()
    
    def adjust_cell_size(self):
        """Adjust cell size based on current grid and screen size, center the grid"""
        if self.is_fullscreen:
            available_height = self.fullscreen_height
            available_width = self.fullscreen_width - LOG_WIDTH - SIDEBAR_WIDTH
        else:
            available_height = self.screen.get_height()
            available_width = self.screen.get_width() - LOG_WIDTH - SIDEBAR_WIDTH
        
        max_cell_height = available_height // self.ROWS
        max_cell_width = available_width // self.COLS
        
        min_cell_size = 12
        max_cell_size = 40
        
        self.CELL = min(max_cell_height, max_cell_width, max_cell_size)
        self.CELL = max(self.CELL, min_cell_size)
        
        if self.CELL < min_cell_size:
            # Find max grid that fits
            max_rows = available_height // min_cell_size
            max_cols = available_width // min_cell_size
            max_grid = min(max_rows, max_cols)
            if max_grid < self.ROWS:
                self.ROWS = max_grid
                self.COLS = max_grid
                self.CELL = min_cell_size
        
        self.grid_width = self.COLS * self.CELL
        self.grid_height = self.ROWS * self.CELL
        
        if self.is_fullscreen:
            available_center_width = self.fullscreen_width - LOG_WIDTH - SIDEBAR_WIDTH
            available_center_height = self.fullscreen_height
        else:
            available_center_width = self.screen.get_width() - LOG_WIDTH - SIDEBAR_WIDTH
            available_center_height = self.screen.get_height()
        
        self.grid_x = LOG_WIDTH + (available_center_width - self.grid_width) // 2
        self.grid_y = (available_center_height - self.grid_height) // 2
        
        # Update spatial hash cell size
        if hasattr(self, 'spatial_hash'):
            self.spatial_hash.cell_size = self.CELL
    
    def validate_position(self, x, y, check_units=True, check_obstacles=True, check_barriers=True):
        """Validate if a position is valid for placement"""
        if not (0 <= x < self.COLS and 0 <= y < self.ROWS):
            return False
        
        if check_units and any(u.is_alive() and u.x == x and u.y == y for u in self.units):
            return False
            
        if check_obstacles and (x, y) in self.indestructible_obstacles:
            return False
            
        if check_barriers:
            for barrier in self.barriers:
                if barrier.x == x and barrier.y == y:
                    return False
                    
        return True
    
    def load_sounds(self):
        """Load sound effects - add your own sound files here"""
        try:
            self.create_placeholder_sounds()
            for sound in self.sounds.values():
                sound.set_volume(0.3)
            self.create_background_music()
            if self.bg_music:
                self.bg_music.set_volume(0.1)
                self.bg_music.play(-1)
        except Exception as e:
            print(f"Could not load sounds: {e}")
            self.sounds = {}
    
    def create_placeholder_sounds(self):
        """Create simple placeholder sounds if no sound files are available"""
        # Attack sound
        attack_sound = pygame.mixer.Sound(buffer=bytes([128] * 8000))
        attack_sound.set_volume(0.2)
        self.sounds["attack"] = attack_sound
        # Heal sound
        heal_sound = pygame.mixer.Sound(buffer=bytes([200] * 6000))
        heal_sound.set_volume(0.2)
        self.sounds["heal"] = heal_sound
        # Death sound
        death_sound = pygame.mixer.Sound(buffer=bytes([50] * 10000))
        death_sound.set_volume(0.3)
        self.sounds["death"] = death_sound
        # Move sound
        move_sound = pygame.mixer.Sound(buffer=bytes([150] * 3000))
        move_sound.set_volume(0.1)
        self.sounds["move"] = move_sound
        # Spawn sound
        spawn_sound = pygame.mixer.Sound(buffer=bytes([180] * 5000))
        spawn_sound.set_volume(0.2)
        self.sounds["spawn"] = spawn_sound
        # Click sound
        click_sound = pygame.mixer.Sound(buffer=bytes([100] * 2000))
        click_sound.set_volume(0.1)
        self.sounds["click"] = click_sound
        # Select sound
        select_sound = pygame.mixer.Sound(buffer=bytes([120] * 2500))
        select_sound.set_volume(0.15)
        self.sounds["select"] = select_sound
        # Special barrier sounds
        thorns_sound = pygame.mixer.Sound(buffer=bytes([180] * 4000))
        thorns_sound.set_volume(0.2)
        self.sounds["thorns"] = thorns_sound
        aura_sound = pygame.mixer.Sound(buffer=bytes([160] * 3000))
        aura_sound.set_volume(0.15)
        self.sounds["aura"] = aura_sound
        # Buff sound
        buff_sound = pygame.mixer.Sound(buffer=bytes([220] * 2000))
        buff_sound.set_volume(0.2)
        self.sounds["buff"] = buff_sound
        # Control point sound
        control_sound = pygame.mixer.Sound(buffer=bytes([180, 200] * 3000))
        control_sound.set_volume(0.2)
        self.sounds["control"] = control_sound
    
    def create_background_music(self):
        """Create subtle background music for the simulation"""
        try:
            sample_rate = 22050
            duration = 10
            num_samples = int(sample_rate * duration)
            music_data = []
            for i in range(num_samples):
                t = float(i) / sample_rate
                base_freq = 220.0
                harmonic1 = 0.3 * math.sin(2 * math.pi * base_freq * t)
                harmonic2 = 0.2 * math.sin(2 * math.pi * base_freq * 1.5 * t)
                harmonic3 = 0.1 * math.sin(2 * math.pi * base_freq * 2.0 * t)
                volume_mod = 0.5 + 0.3 * math.sin(2 * math.pi * 0.1 * t)
                sample = (harmonic1 + harmonic2 + harmonic3) * volume_mod
                pcm_sample = int(sample * 32767)
                music_data.append(pcm_sample & 0xff)
                music_data.append((pcm_sample >> 8) & 0xff)
            music_bytes = bytes(music_data)
            self.bg_music = pygame.mixer.Sound(buffer=music_bytes)
        except Exception as e:
            print(f"Could not create background music: {e}")
            self.bg_music = None
    
    def play_sound(self, sound_name):
        """Play a sound effect if it exists"""
        if sound_name in self.sounds and not self.replay_mode:
            try:
                self.sounds[sound_name].play()
            except:
                pass

    def get_grid_size(self):
        """Ask user for grid size when A is pressed"""
        overlay = pygame.Surface((self.screen.get_width(), self.screen.get_height()))
        overlay.set_alpha(180)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))
        
        input_box = pygame.Rect(
            self.screen.get_width() // 2 - 150,
            self.screen.get_height() // 2 - 50,
            300, 100
        )
        pygame.draw.rect(self.screen, (40, 40, 50), input_box)
        pygame.draw.rect(self.screen, (100, 100, 150), input_box, 3)
        
        title = self.font_big.render("Set Grid Size", True, (255, 255, 255))
        self.screen.blit(title, (input_box.centerx - title.get_width()//2, input_box.y + 10))
        
        current_text = self.font.render(f"Current: {self.ROWS}x{self.COLS}", True, (200, 200, 255))
        self.screen.blit(current_text, (input_box.centerx - current_text.get_width()//2, input_box.y + 40))
        
        instruction = self.font.render("Enter new size (2-48) or press Enter to keep current", True, (180, 180, 180))
        self.screen.blit(instruction, (input_box.centerx - instruction.get_width()//2, input_box.y + 70))
        
        pygame.display.flip()
        
        input_text = ""
        input_active = True
        
        while input_active:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        if input_text:
                            try:
                                size = int(input_text)
                                if 2 <= size <= 48:
                                    self.ROWS = size
                                    self.COLS = size
                                    self.adjust_cell_size()
                            except ValueError:
                                pass
                        return
                    elif event.key == pygame.K_BACKSPACE:
                        input_text = input_text[:-1]
                    elif event.key == pygame.K_ESCAPE:
                        return
                    else:
                        if event.unicode.isdigit():
                            input_text += event.unicode
            
            overlay = pygame.Surface((self.screen.get_width(), self.screen.get_height()))
            overlay.set_alpha(180)
            overlay.fill((0, 0, 0))
            self.screen.blit(overlay, (0, 0))
            
            pygame.draw.rect(self.screen, (40, 40, 50), input_box)
            pygame.draw.rect(self.screen, (100, 100, 150), input_box, 3)
            
            title = self.font_big.render("Set Grid Size", True, (255, 255, 255))
            self.screen.blit(title, (input_box.centerx - title.get_width()//2, input_box.y + 10))
            
            if input_text:
                size_text = self.font_big.render(f"{input_text}x{input_text}", True, (255, 255, 200))
                self.screen.blit(size_text, (input_box.centerx - size_text.get_width()//2, input_box.y + 40))
            else:
                current_text = self.font.render(f"Current: {self.ROWS}x{self.COLS}", True, (200, 200, 255))
                self.screen.blit(current_text, (input_box.centerx - current_text.get_width()//2, input_box.y + 40))
            
            instruction = self.font.render("Enter new size (2-48) or press Enter to keep current", True, (180, 180, 180))
            self.screen.blit(instruction, (input_box.centerx - instruction.get_width()//2, input_box.y + 70))
            
            pygame.display.flip()
            self.clock.tick(30)

    def reset_battlefield(self):
        self.units = []
        self.barriers = []
        self.indestructible_obstacles = set()
        self.terrain = {}  
        self.control_points = []  
        self.next_id = 1
        self.team_sel = 'A'
        self.current_unit_type = 1
        self.current_obstacle_type = "indestructible"
        self.running_sim = False
        self.tps = 8
        self.tick_acc = 0.0
        self.particles = []
        self.replay_mode = False
        self.replay_history = []
        self.replay_index = 0
        self.battle_over = False
        self.winner = None
        self.label_entry_active = False
        self.label_buffer = ""
        self.hovered = None
        self.path_cache = {}
        self.turn = 0
        self.turn_log = []
        self.log_lines = []
        self.log_scroll = 0
        self.sidebar_scroll = 0
        self.sidebar_content_height = 0
        
        # Performance structures
        self.spatial_hash.clear()
        self.unit_positions.clear()
        
        # AI Behavior 
        self.team_ai_behaviors = {
            'A': AIBehavior.DEFAULT,
            'B': AIBehavior.DEFAULT,
            'C': AIBehavior.DEFAULT
        }
        
        # Terrain painting
        self.terrain_painting = False
        self.current_terrain_type = "rough"
        self.paint_radius = 1
        
        # Control point placing
        self.control_point_placing = False

    def add_log_entry(self, message, color_type="info"):
        timestamp = time.strftime("%H:%M:%S")
        self.turn_log.append((f"[{timestamp}] {message}", color_type))
        
    def draw_log(self):
        log_height = self.screen.get_height()
        pygame.draw.rect(self.screen, LOG_BG, (0, 0, LOG_WIDTH, log_height))
        
        header = pygame.Rect(0, 0, LOG_WIDTH, 30)
        pygame.draw.rect(self.screen, (50, 50, 55), header)
        pygame.draw.line(self.screen, (80, 80, 90), (0, 30), (LOG_WIDTH, 30), 2)
        
        title = self.font_big.render("Battle Log", True, (255, 255, 255))
        self.screen.blit(title, (10, 5))
        
        visible_y_start = 35
        visible_height = log_height - visible_y_start
        content_height = len(self.log_lines) * 18
        
        # Scroller in sidebar
        max_scroll = max(0, content_height - visible_height + 50) 
        self.log_scroll = max(-max_scroll, min(0, self.log_scroll))
        
        start_index = int(-self.log_scroll / 18)
        end_index = min(len(self.log_lines), start_index + int(visible_height / 18) + 2)
        
        for i in range(start_index, end_index):
            if i >= 0 and i < len(self.log_lines):
                message, color_type = self.log_lines[i]
                color = LOG_COLORS.get(color_type, TEXT)
                line_y = visible_y_start + self.log_scroll + i * 18
                
                if line_y > 30 and line_y < log_height:
                    if i % 2 == 0:
                        entry_bg = pygame.Rect(0, line_y-2, LOG_WIDTH, 18)
                        pygame.draw.rect(self.screen, (38, 38, 43), entry_bg)
                    
                    surf = self.font.render(message, True, color)
                    self.screen.blit(surf, (10, line_y))

    def draw_grid(self):
        for r in range(self.ROWS):
            for c in range(self.COLS):
                rect = pygame.Rect(self.grid_x + c*self.CELL, self.grid_y + r*self.CELL, 
                                 self.CELL, self.CELL)
                color = GRID_LIGHT if (r+c) % 2 == 0 else GRID_DARK
                pygame.draw.rect(self.screen, color, rect)
                pygame.draw.rect(self.screen, (80, 80, 80), rect, 1)

    def draw_control_points(self):
        current_time = pygame.time.get_ticks()
        for cp in self.control_points:
            px, py = self.grid_x + cp.x*self.CELL, self.grid_y + cp.y*self.CELL
            
            radius_px = cp.radius * self.CELL
            control_surf = pygame.Surface((radius_px * 2, radius_px * 2), pygame.SRCALPHA)
            
            if cp.controlling_team:
                team_color = {
                    'A': CONTROL_POINT_A,
                    'B': CONTROL_POINT_B,
                    'C': CONTROL_POINT_C
                }[cp.controlling_team]
                pygame.draw.circle(control_surf, team_color, (radius_px, radius_px), radius_px)
            else:
                pygame.draw.circle(control_surf, CONTROL_POINT_NEUTRAL, (radius_px, radius_px), radius_px)
                
                # Draw contested flashes if multiple teams have progress
                teams_with_progress = [team for team in ['A', 'B', 'C'] if cp.capture_progress[team] > 0]
                if len(teams_with_progress) > 1:
                    if current_time - cp.last_flash > 500:  # Flash every 500ms
                        cp.last_flash = current_time
                    if (current_time - cp.last_flash) < 250:  # Flash for 250ms
                        pygame.draw.circle(control_surf, CONTROL_FLASH, (radius_px, radius_px), radius_px // 2)
            
            self.screen.blit(control_surf, (px - radius_px + self.CELL//2, py - radius_px + self.CELL//2))
            
            # Draw capture progress bars for contested points
            if not cp.controlling_team:
                for i, team in enumerate(['A', 'B', 'C']):
                    progress = cp.capture_progress[team]
                    if progress > 0:
                        bar_width = int(progress * 0.3)
                        bar_x = px + i * 10
                        bar_y = py - 15
                        team_color = {
                            'A': TEAM_A_COLOR,
                            'B': TEAM_B_COLOR,
                            'C': TEAM_C_COLOR
                        }[team]
                        pygame.draw.rect(self.screen, (40, 40, 40), (bar_x, bar_y, 8, 30))
                        pygame.draw.rect(self.screen, team_color, (bar_x, bar_y + 30 - bar_width, 8, bar_width))
            
            # Draw center symbol
            center_symbol = pygame.Rect(px + self.CELL//2 - 8, py + self.CELL//2 - 8, 16, 16)
            pygame.draw.rect(self.screen, (255, 255, 255), center_symbol, border_radius=4, width=3)
            pygame.draw.line(self.screen, (255, 255, 255), 
                           (px + self.CELL//2 - 4, py + self.CELL//2),
                           (px + self.CELL//2 + 4, py + self.CELL//2), 3)
            pygame.draw.line(self.screen, (255, 255, 255),
                           (px + self.CELL//2, py + self.CELL//2 - 4),
                           (px + self.CELL//2, py + self.CELL//2 + 4), 3)

    def draw_terrain(self):
        """Draw terrain overlay"""
        for (x, y), terrain_type in self.terrain.items():
            if terrain_type != "normal":
                px, py = self.grid_x + x*self.CELL, self.grid_y + y*self.CELL
                color = TERRAIN_COLORS.get(terrain_type, (255, 255, 255, 100))
                if color:
                    terrain_surf = pygame.Surface((self.CELL, self.CELL), pygame.SRCALPHA)
                    terrain_surf.fill(color)
                    self.screen.blit(terrain_surf, (px, py))
                    
                    # Draw terrain pattern
                    if terrain_type == "rough":
                        for i in range(3):
                            offset = i * (self.CELL // 3)
                            pygame.draw.line(self.screen, (100, 80, 60, 100), 
                                          (px + offset, py), 
                                          (px + offset, py + self.CELL), 1)
                    elif terrain_type == "swamp":
                        for i in range(2):
                            y_pos = py + (i + 1) * (self.CELL // 3)
                            points = []
                            for j in range(5):
                                x_pos = px + j * (self.CELL // 4)
                                wave = math.sin(pygame.time.get_ticks() * 0.001 + i * 2 + j) * 2
                                points.append((x_pos, y_pos + wave))
                            if len(points) > 1:
                                pygame.draw.lines(self.screen, (40, 80, 40, 150), False, points, 2)
                    elif terrain_type == "high_ground":
                        center_x, center_y = px + self.CELL//2, py + self.CELL//2
                        pygame.draw.polygon(self.screen, (255, 240, 200, 150), [
                            (center_x, center_y - self.CELL//4),
                            (center_x - self.CELL//6, center_y + self.CELL//8),
                            (center_x + self.CELL//6, center_y + self.CELL//8)
                        ])

    def draw_grid_boundary(self):
        grid_rect = pygame.Rect(self.grid_x - 2, self.grid_y - 2, 
                              self.grid_width + 4, self.grid_height + 4)
        pygame.draw.rect(self.screen, (100, 100, 120), grid_rect, 2)

    def draw_obstacles_and_barriers(self):
        for (x, y) in self.indestructible_obstacles:
            px, py = self.grid_x + x*self.CELL, self.grid_y + y*self.CELL
            pygame.draw.rect(self.screen, OBSTACLE_COLOR, (px, py, self.CELL, self.CELL))
            for i in range(3):
                for j in range(3):
                    tex_x = px + 3 + i * (self.CELL-6)//3
                    tex_y = py + 3 + j * (self.CELL-6)//3
                    tex_color = (40, 80, 40) if (i+j) % 2 == 0 else (60, 100, 60)
                    pygame.draw.rect(self.screen, tex_color, 
                                   (tex_x, tex_y, (self.CELL-6)//3 - 2, (self.CELL-6)//3 - 2))
            pygame.draw.rect(self.screen, (30, 70, 30), (px, py, self.CELL, self.CELL), 2)
            
        for barrier in self.barriers:
            px, py = self.grid_x + barrier.x*self.CELL, self.grid_y + barrier.y*self.CELL
            if barrier.barrier_type == "weak":
                base_color = WEAK_BARRIER_COLOR
                border_color = (180, 150, 120)
                texture_color = (190, 160, 130)
                pattern = "horizontal"
            elif barrier.barrier_type == "strong":
                base_color = STRONG_BARRIER_COLOR
                border_color = (100, 70, 40)
                texture_color = (110, 80, 50)
                pattern = "horizontal"
            elif barrier.barrier_type == "metal":
                base_color = METAL_BARRIER_COLOR
                border_color = (100, 100, 110)
                texture_color = (160, 160, 170)
                pattern = "metal"
            elif barrier.barrier_type == "orange":
                base_color = ORANGE_BARRIER_COLOR
                border_color = (200, 100, 40)
                texture_color = (230, 160, 80)
                pattern = "spikes"
            elif barrier.barrier_type == "teal":
                base_color = TEAL_BARRIER_COLOR
                border_color = (40, 160, 140)
                texture_color = (80, 220, 200)
                pattern = "circular"
            else:
                base_color = WEAK_BARRIER_COLOR
                border_color = (180, 150, 120)
                texture_color = (190, 160, 130)
                pattern = "horizontal"
                
            pygame.draw.rect(self.screen, base_color, (px, py, self.CELL, self.CELL))
            
            if pattern == "horizontal":
                for i in range(1, 4):
                    line_y = py + i * (self.CELL // 4)
                    pygame.draw.line(self.screen, texture_color, (px+2, line_y), (px+self.CELL-2, line_y), 2)
                    
            elif pattern == "metal":
                for i in range(1, 3):
                    for j in range(1, 3):
                        bolt_x = px + i * (self.CELL // 3)
                        bolt_y = py + j * (self.CELL // 3)
                        pygame.draw.circle(self.screen, texture_color, (bolt_x, bolt_y), 3)
                        pygame.draw.circle(self.screen, border_color, (bolt_x, bolt_y), 1)
                pygame.draw.line(self.screen, texture_color, (px+self.CELL//3, py+4), (px+self.CELL//3, py+self.CELL-4), 2)
                pygame.draw.line(self.screen, texture_color, (px+2*self.CELL//3, py+4), (px+2*self.CELL//3, py+self.CELL-4), 2)
                pygame.draw.line(self.screen, texture_color, (px+4, py+self.CELL//3), (px+self.CELL-4, py+self.CELL//3), 2)
                pygame.draw.line(self.screen, texture_color, (px+4, py+2*self.CELL//3), (px+self.CELL-4, py+2*self.CELL//3), 2)
                    
            elif pattern == "spikes":
                for i in range(3):
                    for j in range(3):
                        spike_x = px + 5 + i * (self.CELL-10)//2
                        spike_y = py + 5 + j * (self.CELL-10)//2
                        points = [
                            (spike_x, spike_y),
                            (spike_x + (self.CELL-10)//4, spike_y + (self.CELL-10)//4),
                            (spike_x, spike_y + (self.CELL-10)//2)
                        ]
                        pygame.draw.polygon(self.screen, texture_color, points)
                        
            elif pattern == "circular":
                center_x = px + self.CELL // 2
                center_y = py + self.CELL // 2
                radius = self.CELL // 3
                pygame.draw.circle(self.screen, texture_color, (center_x, center_y), radius, 2)
                pygame.draw.circle(self.screen, texture_color, (center_x, center_y), radius // 2, 2)
                pygame.draw.line(self.screen, texture_color, (center_x - radius//3, center_y), (center_x + radius//3, center_y), 3)
                pygame.draw.line(self.screen, texture_color, (center_x, center_y - radius//3), (center_x, center_y + radius//3), 3)
            
            pygame.draw.rect(self.screen, border_color, (px, py, self.CELL, self.CELL), 3)
            
            if barrier.barrier_type != "teal" and barrier.hp < barrier.max_hp:
                health_ratio = barrier.hp / barrier.max_hp
                health_width = int((self.CELL - 8) * health_ratio)
                health_x = px + 4
                pygame.draw.rect(self.screen, (60, 60, 60), (health_x, py + self.CELL - 10, self.CELL - 8, 6))
                if health_ratio > 0.6: health_color = (100, 255, 100)
                elif health_ratio > 0.3: health_color = (255, 200, 50)
                else: health_color = (255, 80, 80)
                pygame.draw.rect(self.screen, health_color, (health_x, py + self.CELL - 10, health_width, 6))
                if barrier.barrier_type == "metal":
                    health_text = self.font_small.render(f"{barrier.hp}/{barrier.max_hp}", True, (255, 255, 255))
                    self.screen.blit(health_text, (health_x + (self.CELL-8)//2 - health_text.get_width()//2, py + self.CELL - 12))
            
            if barrier.barrier_type == "teal" and barrier.active:
                pulse = (math.sin(pygame.time.get_ticks() * 0.005) + 1) * 0.5
                aura_radius = int(self.CELL * 0.7 + pulse * 5)
                aura_surf = pygame.Surface((aura_radius*2, aura_radius*2), pygame.SRCALPHA)
                aura_color = (*TEAL_BARRIER_COLOR[:3], int(80 + pulse * 40))
                pygame.draw.circle(aura_surf, aura_color, (aura_radius, aura_radius), aura_radius)
                self.screen.blit(aura_surf, (px + self.CELL//2 - aura_radius, py + self.CELL//2 - aura_radius))
                for angle in range(0, 360, 90):
                    rad = math.radians(angle)
                    symbol_x = px + self.CELL//2 + int(math.cos(rad) * self.CELL * 0.4)
                    symbol_y = py + self.CELL//2 + int(math.sin(rad) * self.CELL * 0.4)
                    size = 3
                    pygame.draw.line(self.screen, texture_color, (symbol_x - size, symbol_y), (symbol_x + size, symbol_y), 2)
                    pygame.draw.line(self.screen, texture_color, (symbol_x, symbol_y - size), (symbol_x, symbol_y + size), 2)

    def draw_units(self):
        current_time = pygame.time.get_ticks()
        for u in self.units:
            if not u.is_alive(): 
                continue
                
            # Smooth movements
            u.fx = u.fx + (u.x - u.fx) * 0.3
            u.fy = u.fy + (u.y - u.fy) * 0.3
            px, py = int(self.grid_x + u.fx*self.CELL), int(self.grid_y + u.fy*self.CELL)
            
            if u.team == 'A': 
                color, shadow_color = TEAM_A_COLOR, (40, 120, 200)
                name_text_color = (255, 255, 255) 
            elif u.team == 'B': 
                color, shadow_color = TEAM_B_COLOR, (200, 60, 60)
                name_text_color = (255, 255, 255) 
            else: 
                color, shadow_color = TEAM_C_COLOR, (220, 190, 40)
                name_text_color = (0, 0, 0)  
            
            hit_anim = max(0, 255 - (current_time - u.last_hit) // 2)
            if hit_anim > 0:
                color = (min(255, color[0] + hit_anim), max(0, color[1] - hit_anim//2), max(0, color[2] - hit_anim//2))
            
            # Draw selection ring if hovered
            if self.hovered and self.hovered.id == u.id:
                selection_radius = self.CELL // 2 + 4
                selection_surf = pygame.Surface((selection_radius * 2, selection_radius * 2), pygame.SRCALPHA)
                pulse = (math.sin(current_time * 0.005) + 1) * 0.5
                pygame.draw.circle(selection_surf, (*color[:3], int(150 + pulse * 100)), 
                                 (selection_radius, selection_radius), selection_radius, 3)
                self.screen.blit(selection_surf, (px + self.CELL//2 - selection_radius, py + self.CELL//2 - selection_radius))
            
            pygame.draw.rect(self.screen, shadow_color, (px+4, py+4, self.CELL-6, self.CELL-6), border_radius=8)
            pygame.draw.rect(self.screen, color, (px+3, py+3, self.CELL-6, self.CELL-6), border_radius=8)
            pygame.draw.rect(self.screen, (min(255, color[0]+40), min(255, color[1]+40), min(255, color[2]+40)),
                           (px+5, py+5, self.CELL-10, self.CELL-10), border_radius=6, width=2)
            
            # Draw health bar 
            health_ratio = u.hp / u.max_hp
            bar_width = int((self.CELL - 10) * health_ratio)
            bar_x = px + 5
            bar_y = py + self.CELL - 8
            
            # Health bar bg
            pygame.draw.rect(self.screen, (40, 40, 40), (bar_x, bar_y, self.CELL - 10, 6), border_radius=2)
            
            # Animated health bar 
            if health_ratio > 0.6:
                health_color = (100, 255, 100)
            elif health_ratio > 0.3:
                health_color = (255, 200, 50)
            else:
                health_color = (255, 80, 80)
                
            # Add pulse effect 
            if health_ratio < 0.3:
                pulse_alpha = int(100 + 100 * math.sin(current_time * 0.01))
                pulse_surf = pygame.Surface((bar_width + 4, 10), pygame.SRCALPHA)
                pygame.draw.rect(pulse_surf, (*health_color[:3], pulse_alpha), (0, 0, bar_width + 4, 10), border_radius=3)
                self.screen.blit(pulse_surf, (bar_x - 2, bar_y - 2))
            
            pygame.draw.rect(self.screen, health_color, (bar_x, bar_y, bar_width, 6), border_radius=2)
            
            if u.is_buffed:
                buff_glow = pygame.Surface((self.CELL+4, self.CELL+4), pygame.SRCALPHA)
                pulse = (math.sin(current_time * 0.005) + 1) * 0.5
                glow_alpha = int(80 + pulse * 40)
                pygame.draw.rect(buff_glow, (*LOG_COLORS["buff"][:3], glow_alpha), (0, 0, self.CELL+4, self.CELL+4), border_radius=12, width=3)
                self.screen.blit(buff_glow, (px-2, py-2))
            
            # Draw AI behavior indicator
            current_behavior = u.individual_behavior if u.individual_behavior else u.ai_behavior
            if current_behavior != AIBehavior.DEFAULT:
                behavior_color = {
                    AIBehavior.AGGRESSIVE: (255, 80, 80),
                    AIBehavior.DEFENSIVE: (80, 80, 255),
                    AIBehavior.SUPPORT: (80, 255, 80),
                    AIBehavior.CAPTURE: (255, 200, 80)
                }.get(current_behavior, (255, 255, 255))
                
                behavior_rect = pygame.Rect(px + self.CELL - 12, py + 2, 10, 10)
                pygame.draw.rect(self.screen, behavior_color, behavior_rect, border_radius=2)
                pygame.draw.rect(self.screen, (255, 255, 255), behavior_rect, 1, border_radius=2)
                
                # Draw a small "O" in the corner for individual behavior
                if u.individual_behavior:
                    i_text = self.font_small.render("O", True, (255, 255, 255))
                    self.screen.blit(i_text, (px + self.CELL - 20, py + 2))
            
            if u.label:
                label_bg = pygame.Rect(px + self.CELL//2 - 20, py - 15, 40, 14)
                pygame.draw.rect(self.screen, (40, 40, 40), label_bg, border_radius=3)
                pygame.draw.rect(self.screen, HILIGHT, label_bg, 1, border_radius=3)
                label_text = self.font_small.render(u.label, True, HILIGHT)
                self.screen.blit(label_text, label_text.get_rect(center=(px+self.CELL//2, py-8)))

            name_text = self.font_small.render(u.name, True, name_text_color)
            name_rect = name_text.get_rect(center=(px+self.CELL//2, py+self.CELL//2 - 10))
            self.screen.blit(name_text, name_rect)
            
            hp_text = self.font_small.render(f"{u.hp}", True, HP_TEXT)
            hp_rect = hp_text.get_rect(center=(px+self.CELL//2, py+self.CELL//2 + 10))
            self.screen.blit(hp_text, hp_rect)

            if u.cooldown > 0:
                cd_bg = pygame.Rect(px + 3, py + 3, 18, 18)
                pygame.draw.rect(self.screen, (40, 40, 40, 180), cd_bg, border_radius=4)
                pygame.draw.rect(self.screen, (255, 200, 100, 200), cd_bg, 1, border_radius=4)
                cd_text = self.font_small.render(f"{u.cooldown}", True, (255, 200, 100))
                self.screen.blit(cd_text, (px + 8, py + 7))

            if self.hovered and self.hovered.id == u.id:
                if not self.replay_mode:
                    # Draw attack range
                    range_color = (*color[:3], 30)
                    range_surf = pygame.Surface((self.CELL * (u.rng * 2 + 1), self.CELL * (u.rng * 2 + 1)), pygame.SRCALPHA)
                    pygame.draw.circle(range_surf, range_color, (range_surf.get_width()//2, range_surf.get_height()//2), u.rng * self.CELL)
                    self.screen.blit(range_surf, (px - u.rng * self.CELL, py - u.rng * self.CELL))
                    
                    # Draw movement range
                    move_color = (*color[:3], 20)
                    move_surf = pygame.Surface((self.CELL * (u.spd * 2 + 1), self.CELL * (u.spd * 2 + 1)), pygame.SRCALPHA)
                    pygame.draw.circle(move_surf, move_color, (move_surf.get_width()//2, move_surf.get_height()//2), u.spd * self.CELL)
                    self.screen.blit(move_surf, (px - u.spd * self.CELL, py - u.spd * self.CELL))

        if self.label_entry_active and self.hovered:
            px = self.grid_x + self.hovered.x*self.CELL
            py = self.grid_y + self.hovered.y*self.CELL
            box_rect = pygame.Rect(px, py - 32, self.CELL, 25)
            pygame.draw.rect(self.screen, (20, 20, 30), box_rect, border_radius=4)
            pygame.draw.rect(self.screen, HILIGHT, box_rect, 2, border_radius=4)
            show = self.label_buffer + ("|" if pygame.time.get_ticks()//500 % 2 == 0 else "")
            text = self.font.render(show, True, HILIGHT)
            self.screen.blit(text, text.get_rect(center=box_rect.center))

    def draw_particles(self):
        newp = []
        for p in self.particles:
            px = self.grid_x + p["x"]*self.CELL + self.CELL//2
            py = self.grid_y + p["y"]*self.CELL + self.CELL//2
            
            life_ratio = p["life"] / p.get("max_life", 20)
            
            # glow
            glow_size = int(10 * life_ratio)
            if glow_size > 0:
                glow_surf = pygame.Surface((glow_size*2, glow_size*2), pygame.SRCALPHA)
                glow_color = (*p["color"][:3], int(100 * life_ratio))
                pygame.draw.circle(glow_surf, glow_color, (glow_size, glow_size), glow_size)
                self.screen.blit(glow_surf, (px-glow_size, py-glow_size))
            
            # particle core
            core_size = max(1, int(4 * life_ratio))
            pygame.draw.circle(self.screen, p["color"], (px, py), core_size)
            
            # trail if exists
            if "trail" in p:
                for i, trail_pos in enumerate(p["trail"]):
                    trail_alpha = int(200 * life_ratio * (1 - i/len(p["trail"])))
                    if trail_alpha > 0:
                        trail_x, trail_y = trail_pos
                        trail_px = self.grid_x + trail_x*self.CELL + self.CELL//2
                        trail_py = self.grid_y + trail_y*self.CELL + self.CELL//2
                        trail_size = max(1, int(3 * (1 - i/len(p["trail"]))))
                        trail_surf = pygame.Surface((trail_size*2, trail_size*2), pygame.SRCALPHA)
                        pygame.draw.circle(trail_surf, (*p["color"][:3], trail_alpha), 
                                         (trail_size, trail_size), trail_size)
                        self.screen.blit(trail_surf, (trail_px-trail_size, trail_py-trail_size))
            
            p["life"] -= 1
            if p["life"] > 0: 
                newp.append(p)
        self.particles = newp

    def calculate_team_values(self):
        team_values = {'A': 0, 'B': 0, 'C': 0}
        for u in self.units:
            if u.is_alive(): 
                value = int(u.value) if isinstance(u.value, (int, float)) else 0
                team_values[u.team] += value
        return team_values

    def calculate_control_status(self):
        """Calculate which teams control which points"""
        control_status = {'A': 0, 'B': 0, 'C': 0, 'neutral': 0}
        for cp in self.control_points:
            if cp.controlling_team:
                control_status[cp.controlling_team] += 1
            else:
                control_status['neutral'] += 1
        return control_status

    def draw_sidebar(self):
        x0 = self.screen.get_width() - SIDEBAR_WIDTH
        sidebar_height = self.screen.get_height()
        
        # Background
        pygame.draw.rect(self.screen, SIDEBAR_BG, (x0, 0, SIDEBAR_WIDTH, sidebar_height))
        
        # Header
        header = pygame.Rect(x0, 0, SIDEBAR_WIDTH, 40)
        pygame.draw.rect(self.screen, (60, 60, 70), header)
        pygame.draw.line(self.screen, (80, 80, 90), (x0, 40), (x0 + SIDEBAR_WIDTH, 40), 2)
        title = self.font_big.render("Battle Simulator<Ultimate>", True, (255, 255, 255))
        self.screen.blit(title, (x0 + 10, 10))
        
        # Sidebar Scroll Limiting
        visible_height = sidebar_height - 50
        max_scroll = max(0, self.sidebar_content_height - visible_height)
        self.sidebar_scroll = max(-max_scroll, min(0, self.sidebar_scroll))
        
        content_x = x0 + 10
        current_y = 50 + self.sidebar_scroll
        visible_top = 40
        visible_bottom = sidebar_height

        # Helper to draw dynamic height boxes
        def draw_box(title_text, lines, y_pos):
            line_height = 18
            # Calculate required height: header(40) + lines + padding(10)
            required_height = 40 + (len(lines) * line_height) + 10
            
            box_rect = pygame.Rect(content_x, y_pos, SIDEBAR_WIDTH - 20, required_height)
            
            # Only draw if visible on screen
            if y_pos + required_height > visible_top and y_pos < visible_bottom:
                pygame.draw.rect(self.screen, BOX_COLOR, box_rect, border_radius=8)
                pygame.draw.rect(self.screen, BOX_BORDER, box_rect, 2, border_radius=8)
                
                # Title
                t_surf = self.font_big.render(title_text, True, (255, 255, 255))
                self.screen.blit(t_surf, (content_x + 10, y_pos + 10))
                
                # Lines
                for idx, text in enumerate(lines):
                    color = (220, 220, 220)
                    surf = self.font.render(text, True, color)
                    self.screen.blit(surf, (content_x + 15, y_pos + 40 + idx * line_height))
            
            return required_height + 15

        # 1. Battle Status 
        obstacle_type_names = {
            "indestructible": "Dark Green Obstacle",
            "weak": "Weak Barrier (HP: 50)",
            "strong": "Strong Barrier (HP: 120)",
            "metal": "Metal Barrier (HP: 250)",
            "orange": "Thorns Barrier (HP: 80)",
            "teal": "Healing Aura (Indestructible)",
        }
        
        mode_text = []
        if self.terrain_painting:
            mode_text.append(f"Terrain: Painting ({self.current_terrain_type})")
        elif self.control_point_placing:
            mode_text.append("Mode: Placing Control Points")
        else:
            mode_text.append(f"Mode: Placing {UNIT_TYPES[self.current_unit_type]['name']}")
            
        status_lines = [
            f"Grid: {self.ROWS}x{self.COLS} ({self.CELL}px)",
            f"Team: {self.team_sel}",
            *mode_text,
            f"Obstacle: {obstacle_type_names[self.current_obstacle_type]}",
            f"Status: {'Running' if self.running_sim else 'Paused'}",
            f"Replay: {'On' if self.replay_mode else 'Off'}",
            f"Turn: {self.turn}",
            f"Speed: {self.tps} TPS",
            f"Battle: {'Over' if self.battle_over else 'Active'}",
        ]
        current_y += draw_box("Battle Status", status_lines, current_y)

        # 2. Team Values
        team_values = self.calculate_team_values()
        control_status = self.calculate_control_status()
        team_colors = {'A': TEAM_A_COLOR, 'B': TEAM_B_COLOR, 'C': TEAM_C_COLOR}
        
        # Custom drawing for team values (bars need special handling)
        team_lines_count = 3 * 2 # Text + Bar
        team_box_height = 40 + (3 * 35) + 10
        team_box = pygame.Rect(content_x, current_y, SIDEBAR_WIDTH - 20, team_box_height)
        
        if current_y + team_box_height > visible_top and current_y < visible_bottom:
            pygame.draw.rect(self.screen, BOX_COLOR, team_box, border_radius=8)
            pygame.draw.rect(self.screen, BOX_BORDER, team_box, 2, border_radius=8)
            t_title = self.font_big.render("Team Status", True, (255, 255, 255))
            self.screen.blit(t_title, (content_x + 10, current_y + 10))
            
            ty = current_y + 40
            for team in ['A', 'B', 'C']:
                alive_count = sum(1 for u in self.units if u.is_alive() and u.team == team)
                val_text = f"Team {team}: {team_values[team]} pts, {control_status[team]} CPs, {alive_count} units"
                surf = self.font.render(val_text, True, team_colors[team])
                self.screen.blit(surf, (content_x + 15, ty))
                
                max_value = max(team_values.values()) if team_values.values() else 1
                if max_value > 0:
                    bar_width = int((SIDEBAR_WIDTH - 70) * (team_values[team] / max_value))
                    pygame.draw.rect(self.screen, (*team_colors[team], 100), 
                                   (content_x + 15, ty + 18, bar_width, 8), border_radius=2)
                ty += 35
        current_y += team_box_height + 15

        # 3. Selected Unit
        if self.hovered and self.hovered.is_alive():
            u = self.hovered
            current_behavior = u.individual_behavior if u.individual_behavior else u.ai_behavior
            behavior_source = "Individual" if u.individual_behavior else "Team Default"
            
            # Get terrain effects for this unit
            terrain_type = self.terrain.get((u.x, u.y), "normal")
            terrain_effects = TERRAIN_EFFECTS.get(terrain_type, {})
            
            # Build terrain effects string
            terrain_effect_str = "None"
            if terrain_effects:
                effects_list = []
                for stat, modifier in terrain_effects.items():
                    if modifier > 0:
                        effects_list.append(f"+{modifier} {stat.upper()}")
                    elif modifier < 0:
                        effects_list.append(f"{modifier} {stat.upper()}")
                terrain_effect_str = ", ".join(effects_list)
            
            sel_lines = [
                f"Team: {u.team}",
                f"Class: {u.name}",
                f"Value: {u.value} points",
                f"Label: {u.label if u.label else '-'}",
                f"HP: {u.hp}/{u.max_hp}",
                f"ATK: {u.atk}",
                f"RNG: {u.rng}",
                f"SPD: {u.spd}",
                f"ARM: {u.arm}",
                f"Cooldown: {u.cooldown}",
                f"Position: ({u.x}, {u.y})",
                f"Buff: {'1.5x ATK' if u.is_buffed else 'None'}",
                f"AI: {current_behavior.value} ({behavior_source})",
                f"Terrain: {terrain_type.replace('_', ' ').title()}",
                f"Terrain Effects: {terrain_effect_str}",
                f"Press U to cycle individual behavior",
            ]
        else:
            sel_lines = ["No unit selected"]
        current_y += draw_box("Selected Unit", sel_lines, current_y)

        # 4. Current Selection
        current_unit = UNIT_TYPES[self.current_unit_type]
        current_value = UNIT_VALUES.get(self.current_unit_type, 1)
        cur_lines = [
            f"{current_unit['name']} ({current_value} pts)",
            f"HP:{current_unit['hp']} ATK:{current_unit['atk']} RNG:{current_unit['rng']}",
            f"SPD:{current_unit['spd']} ARM:{current_unit['arm']}"
        ]
        current_y += draw_box("Current Selection", cur_lines, current_y)

        # 5. Unit Stats List (1-0)
        unit_stats_lines = []
        for i in range(1, 11): 
            if i in UNIT_TYPES:
                unit = UNIT_TYPES[i]
                value = UNIT_VALUES.get(i, 1)
                key_name = str(i) if i != 10 else "0"
                unit_stats_lines.append(f"{key_name}: {unit['name']} ({value} pts)")
        current_y += draw_box("Unit Stats (1-0)", unit_stats_lines, current_y)

        # 6. Unit Stats (F1-F12) 
        unit_stats_lines2 = []
        for i in range(11, 23):  
            if i in UNIT_TYPES:
                unit = UNIT_TYPES[i]
                value = UNIT_VALUES.get(i, 1)
                f_key = i - 10  
                key_name = f"F{f_key}"
                unit_stats_lines2.append(f"{key_name}: {unit['name']} ({value} pts)")
        current_y += draw_box("Unit Stats (F1-F12)", unit_stats_lines2, current_y)

        # 6.5. Unit Stats (shift plus 1-0) 
        unit_stats_lines3 = []
        for i in range(25, 35): 
            if i in UNIT_TYPES:
                unit = UNIT_TYPES[i]
                value = UNIT_VALUES.get(i, 1)
                key_name = int(i) - 25 if i != 10 else "0"
                unit_stats_lines3.append(f"{key_name} + SHIFT: {unit['name']} ({value} pts)")
        current_y += draw_box("Unit Stats (1-0 + SHIFT)", unit_stats_lines3, current_y)
        
        # 7. AI Behavior Controls 
        ai_lines = [
            f"Team A AI: {self.team_ai_behaviors['A'].value}",
            f"Team B AI: {self.team_ai_behaviors['B'].value}",
            f"Team C AI: {self.team_ai_behaviors['C'].value}",
            "",
            "AI Types:",
            "  - Default: Standard behavior",
            "  - Aggressive: Attack priority",
            "  - Defensive: Survival priority",
            "  - Support: Heal/buff priority",
            "  - Capture: Control point priority",
            "",
            "Team Hotkeys:",
            "  Shift+A: Set Team A AI",
            "  Shift+B: Set Team B AI",
            "  Shift+C: Set Team C AI",
            "",
            "Individual Hotkey:",
            "  U: Cycle behavior for selected unit",
            "    (I = Individual override)",
        ]
        current_y += draw_box("AI Behavior", ai_lines, current_y)

        # 8. Terrain Painting Controls 
        terrain_lines = [
            f"Terrain Mode: {'ON' if self.terrain_painting else 'OFF'}",
            f"Current: {self.current_terrain_type}",
            f"Radius: {self.paint_radius}",
            "",
            "Terrain Types:",
            "  - Rough: -1 SPD",
            "  - Swamp: -2 SPD, -1 ATK",
            "  - High Ground: +1 RNG",
            "  - Mud: -1 to all stats",
            "",
            "Hotkeys:",
            "  V: Toggle terrain painting",
            "  N: Next terrain type",
            "  Plus (+): Increase paint radius",
            "  Minus (-): Decrease paint radius",
            "  Right-click: Remove terrain",
        ]
        current_y += draw_box("Terrain Painting", terrain_lines, current_y)

        # 9. Control Points
        control_lines = [
            f"Control Points: {len(self.control_points)} placed",
            f"Placing Mode: {'ON' if self.control_point_placing else 'OFF'}",
            "",
            "Control Point Rules:",
            "  - 5x5 radius capture area",
            "  - Units in radius capture for team",
            "  - Capture all points to win",
            "  - Can also win by eliminating all enemies",
            "",
            "Hotkeys:",
            "  P: Toggle control point placing",
            "  Left-click: Place control point",
            "  Right-click: Remove control point",
        ]
        current_y += draw_box("Control Points", control_lines, current_y)

        # 10. General Controls
        controls = [
            "Left click: Place unit/control point",
            "Right click: Place/remove obstacle",
            "A: Change grid size",
            "C: Cycle obstacle type",
            "T: Toggle team (A/B/C)",
            "M: Delete hovered unit",
            "U: Cycle individual unit AI",
            "1-0,F1-F12,SHIFT + 1-0: Select unit type",
            "L: Label hovered unit",
            "Enter: Start battle",
            "Space: Pause/resume",
            "Up/Down: Speed +-",
            "R: Reset battlefield",
            "W: Rewatch battle",
            "Left/Right: Step replay",
            "Mouse wheel: Scroll logs/sidebar",
            "ESC: Exit fullscreen/Quit",
            "Q: Quit program",
        ]
        current_y += draw_box("Controls", controls, current_y)

        # 11. Barrier Types
        barrier_types = [
            "Dark Green: Indestructible",
            "Weak: HP 50 (Brown)",
            "Strong: HP 120 (Dark Brown)",
            "Metal: HP 250 (Grey)",
            "Orange: HP 80, Thorns",
            "Teal: Indestructible, Heals",
        ]
        current_y += draw_box("Barrier Types", barrier_types, current_y)
        
        self.sidebar_content_height = current_y - self.sidebar_scroll

    def draw_overlay(self):
        if self.battle_over and not self.replay_mode:
            overlay = pygame.Surface((self.screen.get_width(), self.screen.get_height()), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            
            center_x = self.grid_x + self.grid_width // 2
            center_y = self.grid_y + self.grid_height // 2
            box_width = 500
            box_height = 180
            box_rect = pygame.Rect(center_x - box_width//2, center_y - box_height//2, box_width, box_height)
            
            pygame.draw.rect(self.screen, (50, 50, 70), box_rect, border_radius=15)
            pygame.draw.rect(self.screen, (100, 100, 120), box_rect, 3, border_radius=15)
            
            victory_font = pygame.font.SysFont('Arial', 36, bold=True)
            victory_text = victory_font.render("BATTLE OVER", True, (255, 255, 100))
            self.screen.blit(victory_text, victory_text.get_rect(center=(center_x, center_y - 40)))
            
            winner_font = pygame.font.SysFont('Arial', 28)
            winner_text = winner_font.render(f"Winner: {self.winner}", True, (255, 255, 255))
            self.screen.blit(winner_text, winner_text.get_rect(center=(center_x, center_y)))
            
            inst_font = pygame.font.SysFont('Arial', 20)
            inst_text = inst_font.render("Press R to reset or W to rewatch the battle", True, (200, 200, 200))
            self.screen.blit(inst_text, inst_text.get_rect(center=(center_x, center_y + 40)))

    # --- Input handling ---
    def handle_mouse(self, e):
        mx, my = e.pos
        if (mx < self.grid_x or mx >= self.grid_x + self.COLS*self.CELL or
            my < self.grid_y or my >= self.grid_y + self.ROWS*self.CELL):
            return
            
        gx = (mx - self.grid_x) // self.CELL
        gy = (my - self.grid_y) // self.CELL
        
        if e.button == 1:
            if self.terrain_painting:
                self.paint_terrain(gx, gy)
            elif self.control_point_placing:
                self.add_control_point(gx, gy)
            else:
                self.add_unit(gx, gy)
                self.play_sound("click")
        elif e.button == 3 and not self.replay_mode and not self.battle_over:
            if self.terrain_painting:
                self.remove_terrain(gx, gy)
            elif self.control_point_placing:
                self.remove_control_point(gx, gy)
            else:
                self.place_obstacle_or_barrier(gx, gy)

    def add_control_point(self, x, y):
        """Add a control point at the specified location"""
        # Validate position
        if not self.validate_position(x, y, check_units=True, check_obstacles=True, check_barriers=True):
            self.add_log_entry(f"Cannot place control point at ({x},{y}) - position invalid", "info")
            return
        
        # -----Check if too close to another control point-----(tester)
        #for cp in self.control_points:
            #distance = math.sqrt((cp.x - x)**2 + (cp.y - y)**2)
            #if distance < cp.radius * 2:  # Minimum distance is 2 radii
                #self.add_log_entry(f"Control point too close to another at ({cp.x},{cp.y})", "info")
                #return
        
        cp = ControlPoint(x=x, y=y, radius=5)
        self.control_points.append(cp)
        self.add_log_entry(f"Placed control point at ({x},{y}) with 5x5 radius", "control")
        self.play_sound("control")

    def remove_control_point(self, x, y):
        """Remove control point at specified location"""
        for cp in self.control_points:
            if cp.x == x and cp.y == y:
                self.control_points.remove(cp)
                self.add_log_entry(f"Removed control point at ({x},{y})", "control")
                self.play_sound("click")
                return

    def paint_terrain(self, x, y):
        """Paint terrain in a radius around the clicked point"""
        for dx in range(-self.paint_radius, self.paint_radius + 1):
            for dy in range(-self.paint_radius, self.paint_radius + 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.COLS and 0 <= ny < self.ROWS:
                    if (nx, ny) not in self.indestructible_obstacles and \
                       not any(b.x == nx and b.y == ny for b in self.barriers):
                        self.terrain[(nx, ny)] = self.current_terrain_type
        self.add_log_entry(f"Painted {self.current_terrain_type} terrain at ({x},{y}) radius {self.paint_radius}", "terrain")
        self.path_cache.clear()

    def remove_terrain(self, x, y):
        """Remove terrain in a radius around the clicked point"""
        for dx in range(-self.paint_radius, self.paint_radius + 1):
            for dy in range(-self.paint_radius, self.paint_radius + 1):
                nx, ny = x + dx, y + dy
                if (nx, ny) in self.terrain:
                    del self.terrain[(nx, ny)]
        self.add_log_entry(f"Removed terrain at ({x},{y}) radius {self.paint_radius}", "terrain")
        self.path_cache.clear()

    def place_obstacle_or_barrier(self, x, y):
        # Validate position
        if not (0 <= x < self.COLS and 0 <= y < self.ROWS):
            return
            
        if any(u.is_alive() and u.x == x and u.y == y for u in self.units):
            self.add_log_entry(f"Cannot place obstacle at ({x},{y}) - unit present", "info")
            return
            
        if (x, y) in self.indestructible_obstacles:
            self.indestructible_obstacles.remove((x, y))
            self.add_log_entry(f"Remove obstacle at ({x},{y})", "obstacle")
            self.path_cache.clear()
            return
            
        for barrier in self.barriers:
            if barrier.x == x and barrier.y == y:
                self.barriers.remove(barrier)
                self.add_log_entry(f"Remove {barrier.barrier_type} barrier at ({x},{y})", "obstacle")
                self.path_cache.clear()
                return
        
        # Remove any terrain 
        if (x, y) in self.terrain:
            del self.terrain[(x, y)]
            
        # Remove any control point
        for cp in self.control_points:
            if cp.x == x and cp.y == y:
                self.control_points.remove(cp)
        
        if self.current_obstacle_type == "indestructible":
            self.indestructible_obstacles.add((x, y))
            self.add_log_entry(f"Place indestructible obstacle at ({x},{y})", "obstacle")
        elif self.current_obstacle_type == "weak":
            self.barriers.append(Barrier(x=x, y=y, hp=50, max_hp=50, barrier_type="weak"))
            self.add_log_entry(f"Place weak barrier at ({x},{y})", "obstacle")
        elif self.current_obstacle_type == "strong":
            self.barriers.append(Barrier(x=x, y=y, hp=120, max_hp=120, barrier_type="strong"))
            self.add_log_entry(f"Place strong barrier at ({x},{y})", "obstacle")
        elif self.current_obstacle_type == "metal":
            self.barriers.append(Barrier(x=x, y=y, hp=250, max_hp=250, barrier_type="metal"))
            self.add_log_entry(f"Place metal barrier at ({x},{y})", "obstacle")
        elif self.current_obstacle_type == "orange":
            self.barriers.append(Barrier(x=x, y=y, hp=80, max_hp=80, barrier_type="orange"))
            self.add_log_entry(f"Place thorns barrier at ({x},{y})", "obstacle")
        elif self.current_obstacle_type == "teal":
            self.barriers.append(Barrier(x=x, y=y, hp=100, max_hp=100, barrier_type="teal", active=True))
            self.add_log_entry(f"Place healing aura at ({x},{y})", "obstacle")
            
        self.path_cache.clear()
        self.play_sound("click")

    def handle_key(self, e):
        if self.label_entry_active:
            if e.key == pygame.K_RETURN:
                if self.hovered: 
                    self.hovered.label = self.label_buffer
                    self.add_log_entry(f"Label '{self.label_buffer}' assigned to {self.hovered.name}({self.hovered.team})", "label")
                self.label_entry_active = False; self.label_buffer = ""
                self.play_sound("select")
            elif e.key == pygame.K_BACKSPACE:
                self.label_buffer = self.label_buffer[:-1]
            else:
                if e.unicode and e.unicode.isprintable():
                    self.label_buffer += e.unicode
            return
                
        if e.key == pygame.K_ESCAPE:
            self.play_sound("select")
            if self.is_fullscreen:
                window_width = min(1600, LOG_WIDTH + self.grid_width + SIDEBAR_WIDTH + 100)
                window_height = min(900, max(600, self.grid_height + 100))
                self.screen = pygame.display.set_mode((window_width, window_height))
                self.is_fullscreen = False
                self.adjust_cell_size()
            else:
                pygame.quit()
                sys.exit()
            return
            
        if e.key == pygame.K_q:
            pygame.quit()
            sys.exit()
            
        if e.key == pygame.K_r and not pygame.key.get_mods() & pygame.KMOD_SHIFT:
            self.reset_battlefield()
            self.play_sound("select")
            return
            
        if e.key == pygame.K_p:
            self.control_point_placing = not self.control_point_placing
            self.terrain_painting = False  # Ensure only one mode is active
            mode = "ON" if self.control_point_placing else "OFF"
            self.add_log_entry(f"Control point placing mode {mode}", "control")
            self.play_sound("select")
            return
            
        if e.key == pygame.K_u and self.hovered:
            self.cycle_unit_individual_behavior()
            return
            
        if e.key == pygame.K_a and not self.replay_mode and not self.running_sim:
            if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                self.set_team_ai_behavior('A')
            else:
                self.play_sound("select")
                self.get_grid_size()
            return
            
        if e.key == pygame.K_b and pygame.key.get_mods() & pygame.KMOD_SHIFT:
            self.set_team_ai_behavior('B')
            return
            
        if e.key == pygame.K_c and not self.replay_mode and not self.battle_over:
            if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                self.set_team_ai_behavior('C')
            else:
                self.cycle_obstacle_type()
            return
            
        if e.key == pygame.K_v:
            self.terrain_painting = not self.terrain_painting
            self.control_point_placing = False  # Ensure only one mode is active
            mode = "ON" if self.terrain_painting else "OFF"
            self.add_log_entry(f"Terrain painting mode {mode}", "terrain")
            self.play_sound("select")
            return
            
        if e.key == pygame.K_n and self.terrain_painting:
            terrain_types = list(TERRAIN_COLORS.keys())[1:]  # Skip "normal"
            current_idx = terrain_types.index(self.current_terrain_type) if self.current_terrain_type in terrain_types else 0
            self.current_terrain_type = terrain_types[(current_idx + 1) % len(terrain_types)]
            self.add_log_entry(f"Selected terrain type: {self.current_terrain_type}", "terrain")
            self.play_sound("click")
            return
            

        if e.key in (pygame.K_PLUS, pygame.K_EQUALS) and self.terrain_painting:
            self.paint_radius = min(12, self.paint_radius + 1)
            self.add_log_entry(f"Paint radius increased to {self.paint_radius}", "terrain")
            self.play_sound("click")
            return
            
        if e.key == pygame.K_MINUS and self.terrain_painting:
            self.paint_radius = max(1, self.paint_radius - 1)
            self.add_log_entry(f"Paint radius decreased to {self.paint_radius}", "terrain")
            self.play_sound("click")
            return
            
        if e.key == pygame.K_RETURN and not self.replay_mode:
            # Record initial state EXACTLY before battle starts
            if not self.replay_history:
                self.record_state(is_initial=True)
            self.running_sim = True
            self.play_sound("select")
            return
            
        elif e.key == pygame.K_SPACE and not self.replay_mode:
            self.running_sim = not self.running_sim
            self.play_sound("select")
            return
            
        elif e.key == pygame.K_UP and not self.replay_mode:
            self.tps = min(60, self.tps + 2)
            self.play_sound("click")
            return
            
        elif e.key == pygame.K_DOWN and not self.replay_mode:
            self.tps = max(1, self.tps - 2)
            self.play_sound("click")
            return
            
        if self.battle_over and not self.replay_mode:
            if e.key == pygame.K_w and self.replay_history:
                self.replay_mode = True
                self.replay_index = 0  
                self.running_sim = False
                self.battle_over = False
                self.add_log_entry("Starting replay from initial placement", "info")
                self.play_sound("select")
                return
                
        if self.replay_mode:
            if e.key == pygame.K_LEFT:
                self.replay_index = max(0, self.replay_index - 1)
                self.play_sound("click")
                return
            elif e.key == pygame.K_RIGHT:
                self.replay_index = min(len(self.replay_history)-1, self.replay_index + 1)
                self.play_sound("click")
                return
            elif e.key == pygame.K_ESCAPE:
                self.replay_mode = False
                self.replay_index = 0
                self.battle_over = True
                self.play_sound("select")
                return
            
        if e.key == pygame.K_l and self.hovered:
            self.label_entry_active = True
            self.label_buffer = self.hovered.label
            self.play_sound("select")
            return
            
        if e.key == pygame.K_t:
            self.toggle_team()
            return
            
        if e.key == pygame.K_m and self.hovered:
            self.add_log_entry(f"{self.hovered.name}({self.hovered.team}) manually deleted", "delete")
            self.hovered.alive = False
            self.hovered.hp = 0
            self.units = [u for u in self.units if u.is_alive()]
            self.hovered = None
            self.play_sound("click")
            return
            
        if pygame.K_1 <= e.key <= pygame.K_9:
            shift_pressed = pygame.key.get_pressed()[pygame.K_LSHIFT] or pygame.key.get_pressed()[pygame.K_RSHIFT]
    
            if shift_pressed:
                shift_number_map = {
                    pygame.K_1: 26,  
                    pygame.K_2: 27,   
                    pygame.K_3: 28,   
                    pygame.K_4: 29,  
                    pygame.K_6: 31,  
                    pygame.K_7: 32,  
                    pygame.K_8: 33,  
                    pygame.K_9: 34,  
                }
        
                if e.key in shift_number_map:
                    self.current_unit_type = shift_number_map[e.key]
                    self.play_sound("select")
            else:
                self.current_unit_type = e.key - pygame.K_0
                self.play_sound("select")
        
        elif e.key == pygame.K_0:
            shift_pressed = pygame.key.get_pressed()[pygame.K_LSHIFT] or pygame.key.get_pressed()[pygame.K_RSHIFT]
    
            if shift_pressed:
                
                self.current_unit_type = 25
                self.play_sound("select")
            else:
                self.current_unit_type = 10
                self.play_sound("select")
        elif e.key == pygame.K_F1: self.current_unit_type = 11; self.play_sound("select")
        elif e.key == pygame.K_F2: self.current_unit_type = 12; self.play_sound("select")
        elif e.key == pygame.K_F3: self.current_unit_type = 13; self.play_sound("select")
        elif e.key == pygame.K_F4: self.current_unit_type = 14; self.play_sound("select")
        elif e.key == pygame.K_F5: self.current_unit_type = 15; self.play_sound("select")
        elif e.key == pygame.K_F6: self.current_unit_type = 16; self.play_sound("select")
        elif e.key == pygame.K_F7: self.current_unit_type = 17; self.play_sound("select")
        elif e.key == pygame.K_F8: self.current_unit_type = 18; self.play_sound("select")
        elif e.key == pygame.K_F9: self.current_unit_type = 19; self.play_sound("select")
        elif e.key == pygame.K_F10: self.current_unit_type = 20; self.play_sound("select")
        elif e.key == pygame.K_F11: self.current_unit_type = 22; self.play_sound("select")  
        elif e.key == pygame.K_F12: self.current_unit_type = 21; self.play_sound("select")  

    def cycle_unit_individual_behavior(self):
        """Cycle individual AI behavior for the hovered unit"""
        if not self.hovered or not self.hovered.is_alive():
            return
            
        u = self.hovered
        behaviors = list(AIBehavior)
        
        if u.individual_behavior is None:
            current_behavior = u.ai_behavior
        else:
            current_behavior = u.individual_behavior
        
        current_index = behaviors.index(current_behavior)
        new_behavior = behaviors[(current_index + 1) % len(behaviors)]
        
        # If we cycled back to the team default, set to None
        if new_behavior == self.team_ai_behaviors[u.team]:
            u.individual_behavior = None
            self.add_log_entry(f"{u.name}({u.team}) individual behavior reset to team default", "ai")
        else:
            u.individual_behavior = new_behavior
            self.add_log_entry(f"{u.name}({u.team}) individual behavior set to {new_behavior.value}", "ai")
        
        self.play_sound("select")

    def set_team_ai_behavior(self, team):
        """Set AI behavior for an entire team"""
        behaviors = list(AIBehavior)
        current_behavior = self.team_ai_behaviors[team]
        current_index = behaviors.index(current_behavior)
        new_behavior = behaviors[(current_index + 1) % len(behaviors)]
        self.team_ai_behaviors[team] = new_behavior
        
        # Update all units in the team that don't have individual behaviors
        for unit in self.units:
            if unit.team == team and unit.individual_behavior is None:
                unit.ai_behavior = new_behavior
        
        self.add_log_entry(f"Team {team} AI set to {new_behavior.value}", "ai")
        self.play_sound("select")

    def toggle_team(self):
        if self.replay_mode or self.battle_over: return
        if self.team_sel == 'A': self.team_sel = 'B'
        elif self.team_sel == 'B': self.team_sel = 'C'
        else: self.team_sel = 'A'
        self.add_log_entry(f"Now placing units for Team {self.team_sel}", "info")
        self.play_sound("select")

    def cycle_obstacle_type(self):
        if self.replay_mode or self.battle_over: return
        obstacle_types = ["indestructible", "weak", "strong", "metal", "orange", "teal"]
        current_index = obstacle_types.index(self.current_obstacle_type)
        self.current_obstacle_type = obstacle_types[(current_index + 1) % len(obstacle_types)]
        
        obstacle_names = {
            "indestructible": "Dark Green Obstacle",
            "weak": "Weak Barrier (HP: 50)",
            "strong": "Strong Barrier (HP: 120)",
            "metal": "Metal Barrier (HP: 250)",
            "orange": "Thorns Barrier (HP: 80)",
            "teal": "Healing Aura (Indestructible)",
        }
        self.add_log_entry(f"Now placing: {obstacle_names[self.current_obstacle_type]}", "info")
        self.play_sound("click")

    def update_hover(self):
        mx, my = pygame.mouse.get_pos()
        if (mx < self.grid_x or mx >= self.grid_x + self.COLS*self.CELL or
            my < self.grid_y or my >= self.grid_y + self.ROWS*self.CELL):
            self.hovered = None
            return
        gx = (mx - self.grid_x) // self.CELL
        gy = (my - self.grid_y) // self.CELL
        self.hovered = None
        for u in self.units:
            if u.is_alive() and u.x == gx and u.y == gy:
                self.hovered = u
                break

    def get_terrain_effects(self, x, y):
        """Get stat modifications for terrain at given position"""
        terrain_type = self.terrain.get((x, y), "normal")
        return TERRAIN_EFFECTS.get(terrain_type, {})

    def get_unit_effective_behavior(self, u):
        """Get the effective AI behavior for a unit (individual or team default)"""
        if u.individual_behavior is not None:
            return u.individual_behavior
        return u.ai_behavior

    def astar(self, start, goal, obstacles, occupied):
        all_obstacles = set(obstacles) | {(b.x, b.y) for b in self.barriers}
        key = (start, goal, frozenset(all_obstacles), frozenset(occupied))
        if key in self.path_cache:
            return self.path_cache[key][:]
        open_set = [(0, start)]
        came_from = {}
        g_score = {start: 0}
        f_score = {start: self.heuristic(start, goal)}
        dirs = [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)]
        while open_set:
            _, current = heapq.heappop(open_set)
            if current == goal:
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path = path[::-1]
                self.path_cache[key] = path
                return path
            for dx, dy in dirs:
                nx, ny = current[0] + dx, current[1] + dy
                neighbor = (nx, ny)
                if not (0 <= nx < self.COLS and 0 <= ny < self.ROWS): continue
                if neighbor in all_obstacles: continue
                if neighbor in occupied and neighbor != goal: continue
                if dx != 0 and dy != 0:
                    if ((current[0]+dx, current[1]) in all_obstacles or 
                        (current[0], current[1]+dy) in all_obstacles or
                        (current[0]+dx, current[1]) in occupied or
                        (current[0], current[1]+dy) in occupied):
                        continue
                # Terrain movement cost
                base_cost = 1.4 if dx != 0 and dy != 0 else 1.0
                terrain_effects = self.get_terrain_effects(nx, ny)
                if "spd" in terrain_effects and terrain_effects["spd"] < 0:
                    terrain_multiplier = 1.5 if terrain_effects["spd"] <= -2 else 1.25
                else:
                    terrain_multiplier = 1.0
                cost = base_cost * terrain_multiplier
                tentative_g = g_score[current] + cost
                if tentative_g < g_score.get(neighbor, 1e9):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self.heuristic(neighbor, goal)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))
        return []

    def heuristic(self, a, b):
        dx, dy = abs(a[0]-b[0]), abs(a[1]-b[1])
        return dx + dy + 0.4 * min(dx, dy)

    def manhattan(self,x1,y1,x2,y2): return abs(x1-x2)+abs(y1-y2)
    
    def euclidean(self, x1, y1, x2, y2):
        return math.sqrt((x1 - x2)**2 + (y1 - y2)**2)

    def cell_free(self,x,y):
        if not (0<=x<self.COLS and 0<=y<self.ROWS): return False
        if (x,y) in self.indestructible_obstacles: return False
        for barrier in self.barriers:
            if barrier.x == x and barrier.y == y:
                return False
        for u in self.units:
            if u.is_alive() and u.x==x and u.y==y: return False
        return True

    def spawn_unit(self, type_id, team, x, y):
        if not self.validate_position(x, y):
            self.add_log_entry(f"Cannot spawn unit at ({x},{y}) - invalid position", "info")
            return None
            
        ut = UNIT_TYPES[type_id]
        unit_value = UNIT_VALUES.get(type_id, 1)
        u = Unit(self.next_id, team, x, y,
                 hp=ut["hp"], max_hp=ut["hp"], atk=ut["atk"], rng=ut["rng"],
                 spd=ut["spd"], arm=ut["arm"], name=ut["name"], value=unit_value)
        u.fx, u.fy = float(x), float(y)
        u.ai_behavior = self.team_ai_behaviors[team] 
        self.units.append(u)
        self.next_id += 1
        
        # Update spatial hash
        self.spatial_hash.add(x, y, u)
        self.unit_positions[(x, y)] = u.id
        
        self.add_log_entry(f"Spawn {u.name}({u.team}) at ({x},{y}) - {unit_value} points", "spawn")
        self.play_sound("spawn")
        return u

    def add_unit(self, x, y):
        if self.replay_mode or self.battle_over: return
        if not self.validate_position(x, y, check_units=True, check_obstacles=True, check_barriers=True):
            self.add_log_entry(f"Cannot place unit at ({x},{y}) - position invalid", "info")
            return
        self.spawn_unit(self.current_unit_type, self.team_sel, x, y)

    def sim_tick(self):
        self.turn += 1
        self.add_log_entry(f"--- Turn {self.turn} ---", "turn")
        self.particles = [p for p in self.particles if p["life"] > 0]
        
        occupied_positions = {(u.x, u.y): u.id for u in self.units if u.is_alive()}
        
        self.process_teal_barrier_healing()
        self.process_buff_auras()
        self.process_control_points()
        
        # Clean up dead units BEFORE processing turns
        self.units = [u for u in self.units if u.is_alive()]
        
        current_time = pygame.time.get_ticks()
        if current_time - self.last_optimization_time > 1000: 
            self.optimize_spatial_hash()
            self.last_optimization_time = current_time
        
        acting = sorted([u for u in self.units if u.is_alive()], key=lambda w: w.spd, reverse=True)
        for u in acting:
            self.apply_terrain_effects(u)
            
            self.act_unit(u, occupied_positions)
            
        self.units = [u for u in self.units if u.is_alive()]
        
        self.log_lines.extend(self.turn_log)
        if len(self.log_lines) > 5000:
            self.log_lines = self.log_lines[-5000:]
        self.turn_log = []
        
        self.record_state()
        self.check_battle_end()
    
    def apply_terrain_effects(self, unit):
        """Apply terrain effects to a unit's stats"""
        terrain_effects = self.get_terrain_effects(unit.x, unit.y)
        
        unit.terrain_modifiers = {"spd": 0, "atk": 0, "rng": 0, "arm": 0}
        
        for stat, modifier in terrain_effects.items():
            if hasattr(unit, stat):
                original_value = getattr(unit, stat)
                unit.terrain_modifiers[stat] = modifier
                setattr(unit, stat, max(1, original_value + modifier))
    
    def clear_terrain_effects(self, unit):
        """Clear terrain effects from a unit's stats"""
        for stat, modifier in unit.terrain_modifiers.items():
            if hasattr(unit, stat) and modifier != 0:
                current_value = getattr(unit, stat)
                setattr(unit, stat, max(1, current_value - modifier))
        unit.terrain_modifiers = {"spd": 0, "atk": 0, "rng": 0, "arm": 0}
    
    def optimize_spatial_hash(self):
        """Optimize spatial hash by rebuilding it"""
        self.spatial_hash.clear()
        self.unit_positions.clear()
        for u in self.units:
            if u.is_alive():
                self.spatial_hash.add(u.x, u.y, u)
                self.unit_positions[(u.x, u.y)] = u.id
    
    def process_control_points(self):
        """Update control point capture progress"""
        for cp in self.control_points:
            units_in_radius = {}
            for team in ['A', 'B', 'C']:
                units_in_radius[team] = 0
            
            for unit in self.units:
                if unit.is_alive():
                    distance = self.euclidean(unit.x, unit.y, cp.x, cp.y)
                    if distance <= cp.radius:
                        units_in_radius[unit.team] += 1
            
            # Determine which team has most units in radius
            max_units = max(units_in_radius.values())
            controlling_teams = [team for team, count in units_in_radius.items() if count == max_units and count > 0]
            
            if len(controlling_teams) == 1:
                # One team has majority
                controlling_team = controlling_teams[0]
                if cp.controlling_team != controlling_team:
                    # Increase capture progress for controlling team
                    cp.capture_progress[controlling_team] = min(100, cp.capture_progress[controlling_team] + 2)
                    
                    # Decrease for other teams
                    for other_team in ['A', 'B', 'C']:
                        if other_team != controlling_team:
                            cp.capture_progress[other_team] = max(0, cp.capture_progress[other_team] - 1)
                    
                    if cp.capture_progress[controlling_team] == 100:
                        cp.controlling_team = controlling_team
                        self.add_log_entry(f"Team {controlling_team} captures control point at ({cp.x},{cp.y})!", "control")
                        self.play_sound("control")
            elif len(controlling_teams) > 1:
                # Contested - decrease all progress
                for team in ['A', 'B', 'C']:
                    cp.capture_progress[team] = max(0, cp.capture_progress[team] - 1)
            else:
                # No units in radius - decay progress
                for team in ['A', 'B', 'C']:
                    cp.capture_progress[team] = max(0, cp.capture_progress[team] - 1)
                    
                # If all progress decays to 0, point becomes neutral
                if all(progress == 0 for progress in cp.capture_progress.values()):
                    cp.controlling_team = None

    def process_buff_auras(self):
        for u in self.units:
            u.attack_multiplier = 1.0
            u.is_buffed = False
        
        for u in self.units:
            if u.is_alive() and (u.name == "Berserker" or u.name == "Druid" or u.name == "Warlock"):
                buff_applied = False
                for ally in self.units:
                    if (ally.is_alive() and ally.team == u.team and 
                        ally != u and self.manhattan(u.x, u.y, ally.x, ally.y) <= 2):
                        ally.attack_multiplier = 1.5
                        ally.is_buffed = True
                        buff_applied = True
                if buff_applied:
                    self.particles.append({"x": u.x, "y": u.y, "color": LOG_COLORS["buff"], "life": 15, "max_life": 15})
                    self.add_log_entry(f"{u.name}({u.team}) buffs nearby allies' damage by 1.5x", "buff")
                    self.play_sound("buff")

    def process_teal_barrier_healing(self):
        for barrier in self.barriers:
            if barrier.barrier_type == "teal" and barrier.active:
                for unit in self.units:
                    if unit.is_alive() and self.manhattan(barrier.x, barrier.y, unit.x, unit.y) <= 2:
                        if unit.hp < unit.max_hp:
                            old_hp = unit.hp
                            unit.hp = min(unit.max_hp, unit.hp + 5)
                            heal_amount = unit.hp - old_hp
                            if heal_amount > 0:
                                self.particles.append({
                                    "x": unit.x, "y": unit.y, 
                                    "color": (60, 255, 180), 
                                    "life": 8, "max_life": 8
                                })
                                self.add_log_entry(f"Healing aura heals {unit.name}({unit.team}) for {heal_amount} HP", "barrier_heal")
                                self.play_sound("aura")

    def find_best_target(self, u, enemies):
        """Find best target based on AI behavior"""
        if not enemies:
            return None
        
        effective_behavior = self.get_unit_effective_behavior(u)
            
        if effective_behavior == AIBehavior.AGGRESSIVE:
            # Prioritize low HP enemies within range
            best_target = None
            best_score = -99999999999999999999
            for enemy in enemies:
                distance = self.manhattan(u.x, u.y, enemy.x, enemy.y)
                in_range = distance <= u.rng
                hp_ratio = enemy.hp / enemy.max_hp
                # Score: prioritize in-range, low HP, high value targets
                score = (100 if in_range else 0) + (1 - hp_ratio) * 50 + enemy.value * 2
                if score > best_score:
                    best_score = score
                    best_target = enemy
            return best_target
            
        elif effective_behavior == AIBehavior.DEFENSIVE:
            # Prioritize safety - attack from maximum range if possible
            best_target = None
            best_distance = 9999
            for enemy in enemies:
                distance = self.manhattan(u.x, u.y, enemy.x, enemy.y)
                if distance <= u.rng:
                    if distance > best_distance:  # Prefer farther targets (safer)
                        best_distance = distance
                        best_target = enemy
            return best_target or enemies[0]  # Fallback to first enemy
            
        elif effective_behavior == AIBehavior.SUPPORT:
            # For healers, prioritize healing over attacking
            if u.name in HEALER_NAMES:
                return None  # Let healing logic handle it
            # For others, attack but prioritize staying near allies
            allies_nearby = sum(1 for a in self.units if a.is_alive() and a.team == u.team and 
                               self.manhattan(u.x, u.y, a.x, a.y) <= 2)
            if allies_nearby < 2:
                # Move toward allies instead of attacking
                return None
            # Attack nearest enemy
            return min(enemies, key=lambda e: self.manhattan(u.x, u.y, e.x, e.y))
            
        elif effective_behavior == AIBehavior.CAPTURE:
            # Prioritize capturing control points
            # First check if there are neutral or enemy-controlled points
            for cp in self.control_points:
                if cp.controlling_team != u.team:
                    distance = self.manhattan(u.x, u.y, cp.x, cp.y)
                    if distance <= cp.radius:
                        # Already at a point, can attack nearby enemies
                        break
                    else:
                        # Move toward the point instead of attacking
                        return None
            # If at a point or all points controlled, attack normally
            return min(enemies, key=lambda e: self.manhattan(u.x, u.y, e.x, e.y))
            
        else:  # DEFAULT
            # Standard behavior - nearest enemy
            return min(enemies, key=lambda e: self.manhattan(u.x, u.y, e.x, e.y))

    def find_nearest_control_point(self, u):
        """Find nearest control point that isn't controlled by the unit's team"""
        nearest = None
        nearest_distance = 9999
        for cp in self.control_points:
            if cp.controlling_team != u.team:
                distance = self.manhattan(u.x, u.y, cp.x, cp.y)
                if distance < nearest_distance:
                    nearest_distance = distance
                    nearest = cp
        return nearest

    def act_unit(self, u, occupied_positions):
        if not u.is_alive():
            return
            
        if u.cooldown > 0:
            u.cooldown -= 1
            return

        effective_behavior = self.get_unit_effective_behavior(u)

        # Apply AI behavior specific actions
        if effective_behavior == AIBehavior.DEFENSIVE and u.hp < u.max_hp * 1:
            # Try to retreat if low health
            allies = [a for a in self.units if a.is_alive() and a.team == u.team and a != u]
            if allies:
                closest_ally = min(allies, key=lambda a: self.manhattan(u.x, u.y, a.x, a.y))
                if self.manhattan(u.x, u.y, closest_ally.x, closest_ally.y) > 2:
                    # Move toward ally
                    self.move_toward(u, closest_ally.x, closest_ally.y, occupied_positions)
                    return
        
        # Check for capture AI behavior
        if effective_behavior == AIBehavior.CAPTURE:
            nearest_cp = self.find_nearest_control_point(u)
            if nearest_cp:
                distance = self.euclidean(u.x, u.y, nearest_cp.x, nearest_cp.y)
                if distance > nearest_cp.radius:
                    # Move toward control point
                    self.move_toward(u, nearest_cp.x, nearest_cp.y, occupied_positions)
                    return

        if (u.name == "Paladin" or u.name == "Phoenix" or u.name == "Statue" or u.name == "Sorcerer"):
            healed = 0
            for ally in self.units: 
                if ally.is_alive() and ally.team == u.team and self.manhattan(u.x, u.y, ally.x, ally.y) <= 2 and ally.hp < ally.max_hp:
                    ally.hp = min(ally.max_hp, ally.hp + 2)
                    healed += 2
            if healed:
                self.add_log_entry(f"{u.name}({u.team}) aura heals allies for {healed}", "ability")

        if (u.name == "Berserker" or u.name == "Warlock") and u.hp < u.max_hp // 2:
            u.atk = UNIT_TYPES[8]["atk"] + 8
            self.add_log_entry(f"{u.name}({u.team}) enters rage mode!", "ability")

        if u.name == "Engineer" and random.randint(1, 10) == 1:
            nx, ny = self.find_free_adjacent(u.x, u.y)
            if nx is not None:
                self.spawn_unit(23, u.team, nx, ny)
                self.add_log_entry(f"Engineer({u.team}) spawns Turret at ({nx},{ny})", "spawn")

        if u.name == "Necromancer" and random.randint(1, 10) == 1:
            nx, ny = self.find_free_adjacent(u.x, u.y)
            if nx is not None:
                self.spawn_unit(24, u.team, nx, ny)
                self.add_log_entry(f"Necromancer({u.team}) spawns Skeleton at ({nx},{ny})", "spawn")

        if u.name in HEALER_NAMES:
            ally = self.find_wounded_ally(u)
            if ally:
                heal_amt = 15 if u.name != "Monk" else 12
                old = ally.hp
                ally.hp = min(ally.max_hp, ally.hp + heal_amt)
                u.cooldown = 1
                self.add_log_entry(f"{u.name}({u.team}) heals {ally.name} to {ally.hp} (+{ally.hp-old})", "heal")
                self.play_sound("heal")
                return

        barrier_in_range = self.find_barrier_in_range(u)
        if barrier_in_range:
            barrier, distance = barrier_in_range
            if barrier.barrier_type == "orange":
                thorns_damage = max(1, 5 - u.arm)
                u.hp -= thorns_damage
                u.last_hit = pygame.time.get_ticks()
                self.particles.append({
                    "x": u.x, "y": u.y, 
                    "color": (255, 100, 60), 
                    "life": 8, "max_life": 8
                })
                self.add_log_entry(f"Thorns barrier damages {u.name}({u.team}) for {thorns_damage} HP", "barrier_thorns")
                self.play_sound("thorns")
                
            if barrier.barrier_type != "teal":
                dmg = max(1, u.atk)
                barrier.hp -= dmg
                u.cooldown = 2
                self.add_log_entry(f"{u.name}({u.team}) hits {barrier.barrier_type} barrier at ({barrier.x},{barrier.y}) for {dmg} -> {max(0,barrier.hp)} HP", "barrier_damage")
                self.play_sound("attack")
                if barrier.hp <= 0:
                    self.barriers.remove(barrier)
                    self.add_log_entry(f"{barrier.barrier_type} barrier at ({barrier.x},{barrier.y}) destroyed!", "barrier_destroy")
                    self.path_cache.clear()
                    self.play_sound("death")
            else:
                u.cooldown = 2
                self.add_log_entry(f"{u.name}({u.team}) hits indestructible healing aura at ({barrier.x},{barrier.y})", "barrier_damage")
                self.play_sound("attack")
            return

        # Find enemies based on AI behavior
        enemies = [v for v in self.units if v.is_alive() and v.team != u.team]
        target = self.find_best_target(u, enemies)
        
        if not target:
            if effective_behavior == AIBehavior.SUPPORT and u.name not in HEALER_NAMES:
                # Support units try to stay near allies
                allies = [a for a in self.units if a.is_alive() and a.team == u.team and a != u]
                if allies:
                    avg_x = sum(a.x for a in allies) // len(allies)
                    avg_y = sum(a.y for a in allies) // len(allies)
                    self.move_toward(u, avg_x, avg_y, occupied_positions)
            return

        best = self.manhattan(u.x, u.y, target.x, target.y)

        if best <= u.rng:
            effective_atk = int(u.atk * u.attack_multiplier)
            dmg = max(1, effective_atk - target.arm)
            target.hp -= dmg
            target.last_hit = pygame.time.get_ticks()
            
            if target.hp <= 0:
                target.hp = 0
                target.alive = False
                self.add_log_entry(f"{target.name}({target.team}) dies (-{target.value} points)", "death")
                self.play_sound("death")
                
                if u.name == "Necromancer" and best <= 4:
                    nx, ny = self.find_free_adjacent(u.x, u.y)
                    if nx is not None:
                        self.spawn_unit(24, u.team, nx, ny)
                        self.add_log_entry(f"Necromancer({u.team}) raises Skeleton at ({nx},{ny})", "spawn")
            else:
                particle = {
                    "x": target.x, "y": target.y, 
                    "color": (255, 60, 60), 
                    "life": 10, "max_life": 10
                }
                self.particles.append(particle)
                
                u.cooldown = 2
                self.add_log_entry(f"{u.name}({u.team}) hits {target.name}({target.team}) for {dmg} -> {target.hp} HP", "damage")
                self.play_sound("attack")

            if u.name == "Bomber":
                for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)]:
                    sx, sy = target.x + dx, target.y + dy
                    for w in self.units:
                        if w.is_alive() and w.team != u.team and w.x == sx and w.y == sy:
                            sdmg = max(1, effective_atk//2 - w.arm)
                            w.hp -= sdmg
                            w.last_hit = pygame.time.get_ticks()
                            self.particles.append({
                                "x": w.x, "y": w.y, 
                                "color": (255, 140, 40), 
                                "life": 8, "max_life": 8
                            })
                            self.add_log_entry(f"Bomber splash hits {w.name}({w.team}) for {sdmg} -> {max(0,w.hp)} HP", "damage")
                            
                            if w.hp <= 0:
                                w.hp = 0
                                w.alive = False
                                self.add_log_entry(f"{w.name}({w.team}) dies (-{w.value} points)", "death")
                                self.play_sound("death")
            
            if u.name == "SUPER TANK":
                splash_radius = 2
                splash_targets = []
                for dx in range(-splash_radius, splash_radius + 1):
                    for dy in range(-splash_radius, splash_radius + 1):
                        if dx == 0 and dy == 0: continue
                        sx, sy = target.x + dx, target.y + dy
                        for w in self.units:
                            if w.is_alive() and w.team != u.team and w.x == sx and w.y == sy:
                                splash_targets.append(w)
                for splash_target in splash_targets:
                    splash_dmg = max(1, effective_atk//3 - splash_target.arm)
                    splash_target.hp -= splash_dmg
                    splash_target.last_hit = pygame.time.get_ticks()
                    self.particles.append({
                        "x": splash_target.x, "y": splash_target.y, 
                        "color": (255, 100, 40), 
                        "life": 8, "max_life": 8
                    })
                    self.add_log_entry(f"SUPER TANK splash hits {splash_target.name}({splash_target.team}) for {splash_dmg} -> {max(0,splash_target.hp)} HP", "damage")
                    
                    if splash_target.hp <= 0:
                        splash_target.hp = 0
                        splash_target.alive = False
                        self.add_log_entry(f"{splash_target.name}({splash_target.team}) dies (-{splash_target.value} points)", "death")
                        self.play_sound("death")

            return

        # Move toward target
        self.move_toward(u, target.x, target.y, occupied_positions)
        
        self.clear_terrain_effects(u)

    def move_toward(self, u, target_x, target_y, occupied_positions):
        """Move unit toward target position"""
        occupied_set = set(occupied_positions.keys())
        all_obstacles = self.indestructible_obstacles | {(b.x, b.y) for b in self.barriers}
        path = self.astar((u.x, u.y), (target_x, target_y), all_obstacles, occupied_set)
        
        if (u.x, u.y) in occupied_positions:
            del occupied_positions[(u.x, u.y)]
        
        if path:
            steps_moved = 0
            for step in range(min(u.spd, len(path))):
                next_pos = path[step]
                if next_pos in occupied_positions: break
                dx, dy = next_pos[0] - (u.x if step == 0 else path[step-1][0]), next_pos[1] - (u.y if step == 0 else path[step-1][1])
                if dx != 0 and dy != 0:
                    prev_x = u.x if step == 0 else path[step-1][0]
                    prev_y = u.y if step == 0 else path[step-1][1]
                    if ((prev_x+dx, prev_y) in all_obstacles or 
                        (prev_x, prev_y+dy) in all_obstacles or
                        (prev_x+dx, prev_y) in occupied_positions or
                        (prev_x, prev_y+dy) in occupied_positions):
                        break
                u.x, u.y = next_pos
                steps_moved += 1
                occupied_positions[(u.x, u.y)] = u.id
            
            if steps_moved > 0:
                self.add_log_entry(f"{u.name}({u.team}) moves {steps_moved} steps to ({u.x},{u.y})", "move")
                self.play_sound("move")
            elif u.spd > 0:
                self.add_log_entry(f"{u.name}({u.team}) blocked, cannot move", "move")
            if steps_moved == 0:
                occupied_positions[(u.x, u.y)] = u.id
        else:
            moved = False
            for attempt in range(u.spd, 0, -1):
                dx = 1 if target_x > u.x else -1 if target_x < u.x else 0
                dy = 1 if target_y > u.y else -1 if target_y < u.y else 0
                nx, ny = u.x + dx * attempt, u.y + dy * attempt
                path_clear = True
                for i in range(1, attempt + 1):
                    check_x = u.x + dx * i
                    check_y = u.y + dy * i
                    if not (0 <= check_x < self.COLS and 0 <= check_y < self.ROWS):
                        path_clear = False; break
                    if (check_x, check_y) in all_obstacles:
                        path_clear = False; break
                    if (check_x, check_y) in occupied_positions:
                        path_clear = False; break
                if path_clear:
                    u.x, u.y = nx, ny
                    occupied_positions[(u.x, u.y)] = u.id
                    self.add_log_entry(f"{u.name}({u.team}) moves {attempt} steps to ({u.x},{u.y})", "move")
                    if attempt > 0: self.play_sound("move")
                    moved = True
                    break
            if not moved:
                self.add_log_entry(f"{u.name}({u.team}) blocked, cannot move", "move")
                occupied_positions[(u.x, u.y)] = u.id

    def find_barrier_in_range(self, u):
        closest_barrier = None
        closest_distance = 1e9
        for barrier in self.barriers:
            if barrier.barrier_type == "teal": continue
            distance = self.manhattan(u.x, u.y, barrier.x, barrier.y)
            if distance <= u.rng and distance < closest_distance:
                closest_distance = distance
                closest_barrier = barrier
        if closest_barrier: return closest_barrier, closest_distance
        return None

    def find_free_adjacent(self, x, y):
        dirs = [(-1,0),(1,0),(0,-1),(0,1)]
        random.shuffle(dirs)
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            if self.cell_free(nx, ny): return nx, ny
        return None, None

    def find_wounded_ally(self, u):
        target, lowest = None, 1.01
        for a in self.units:
            if not a.is_alive() or a.team != u.team: continue
            if a.hp >= a.max_hp: continue
            d = self.manhattan(u.x, u.y, a.x, a.y)
            if d <= u.rng:
                ratio = a.hp / a.max_hp
                if ratio < lowest:
                    lowest = ratio; target = a
        return target

    def record_state(self, is_initial=False):
        unit_snap = [(u.id, u.team, u.x, u.y, u.hp, u.alive, u.name, u.label, u.value, 
                     u.ai_behavior.value, u.individual_behavior.value if u.individual_behavior else None) 
                    for u in self.units if u.is_alive()]
        barrier_snap = [(b.x, b.y, b.hp, b.max_hp, b.barrier_type, b.active) for b in self.barriers]
        obstacle_snap = list(self.indestructible_obstacles)
        terrain_snap = list(self.terrain.items())
        control_snap = [(cp.x, cp.y, cp.radius, cp.controlling_team, cp.capture_progress.copy()) for cp in self.control_points]
        if is_initial: state_label = "Initial Placement"
        else: state_label = f"Turn {self.turn}"
        self.replay_history.append((unit_snap, barrier_snap, obstacle_snap, terrain_snap, control_snap, state_label))

    def check_battle_end(self):
        alive_teams = set()
        for u in self.units:
            if u.is_alive():
                alive_teams.add(u.team)
    
        control_status = self.calculate_control_status()
        teams_with_points = [team for team in ['A', 'B', 'C'] if control_status[team] > 0]
        
        # Victory conditions:
        # 1. A team controls ALL control points (if any exist)
        # 2. Only one team has units alive
        # 3. If no control points, elimination is the only win condition
        
        winner = None
        if self.control_points:
            for team in ['A', 'B', 'C']:
                if control_status[team] == len(self.control_points) and len(self.control_points) > 0:
                    winner = f"Team {team} (controls all {len(self.control_points)} points)"
                    break
            
            if not winner and len(alive_teams) <= 1:
                if len(alive_teams) == 1:
                    winning_team = next(iter(alive_teams))
                    team_value = self.calculate_team_values()[winning_team]
                    winner = f"Team {winning_team} ({team_value} points, eliminated enemies)"
                else:
                    winner = "No one (draw)"
        else:
            if len(alive_teams) <= 1:
                if len(alive_teams) == 1:
                    winning_team = next(iter(alive_teams))
                    team_value = self.calculate_team_values()[winning_team]
                    winner = f"Team {winning_team} ({team_value} points)"
                else:
                    winner = "No one (draw)"
        
        if winner:
            self.running_sim = False
            self.battle_over = True
            self.winner = winner
            self.add_log_entry(f"Battle ends: {winner} wins", "turn")
            self.record_state()

    def run(self):
        while True:
            dt = self.clock.tick(60) / 1000.0
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit(); sys.exit(0)
                elif e.type == pygame.KEYDOWN:
                    self.handle_key(e)
                elif e.type == pygame.MOUSEBUTTONDOWN:
                    self.handle_mouse(e)
                elif e.type == pygame.MOUSEWHEEL:
                    mx, my = pygame.mouse.get_pos()
                    if mx < LOG_WIDTH:
                        self.log_scroll += e.y * 24
                    elif mx >= self.screen.get_width() - SIDEBAR_WIDTH:
                        self.sidebar_scroll += e.y * 24

            self.update_hover()

            if self.running_sim and not self.replay_mode and not self.battle_over:
                self.tick_acc += dt
                step = 1.0 / max(1, self.tps)
                while self.tick_acc >= step:
                    self.tick_acc -= step
                    self.sim_tick()

            self.screen.fill(BG)
            self.draw_log()
            self.draw_grid()
            self.draw_terrain()  # Draw terrain under everything
            self.draw_control_points()  # Draw control points
            self.draw_grid_boundary()
            self.draw_obstacles_and_barriers()

            if self.replay_mode:
                if self.replay_history and self.replay_index < len(self.replay_history):
                    unit_snap, barrier_snap, obstacle_snap, terrain_snap, control_snap, state_label = self.replay_history[self.replay_index]
                    
                    # Draw terrain in replay
                    for (x, y), terrain_type in terrain_snap:
                        if terrain_type != "normal":
                            px, py = self.grid_x + x*self.CELL, self.grid_y + y*self.CELL
                            color = TERRAIN_COLORS.get(terrain_type, (255, 255, 255, 100))
                            if color:
                                terrain_surf = pygame.Surface((self.CELL, self.CELL), pygame.SRCALPHA)
                                terrain_surf.fill(color)
                                self.screen.blit(terrain_surf, (px, py))
                    
                    # Draw control points in replay
                    for (x, y, radius, controlling_team, capture_progress) in control_snap:
                        px, py = self.grid_x + x*self.CELL, self.grid_y + y*self.CELL
                        radius_px = radius * self.CELL
                        control_surf = pygame.Surface((radius_px * 2, radius_px * 2), pygame.SRCALPHA)
                        
                        if controlling_team:
                            team_color = {
                                'A': CONTROL_POINT_A,
                                'B': CONTROL_POINT_B,
                                'C': CONTROL_POINT_C
                            }[controlling_team]
                            pygame.draw.circle(control_surf, team_color, (radius_px, radius_px), radius_px)
                        else:
                            pygame.draw.circle(control_surf, CONTROL_POINT_NEUTRAL, (radius_px, radius_px), radius_px)
                        
                        self.screen.blit(control_surf, (px - radius_px + self.CELL//2, py - radius_px + self.CELL//2))
                    
                    # Draw obstacles
                    for (x, y) in obstacle_snap:
                        px, py = self.grid_x + x*self.CELL, self.grid_y + y*self.CELL
                        pygame.draw.rect(self.screen, OBSTACLE_COLOR, (px, py, self.CELL, self.CELL))
                        for i in range(3):
                            for j in range(3):
                                tex_x = px + 3 + i * (self.CELL-6)//3
                                tex_y = py + 3 + j * (self.CELL-6)//3
                                tex_color = (40, 80, 40) if (i+j) % 2 == 0 else (60, 100, 60)
                                pygame.draw.rect(self.screen, tex_color, (tex_x, tex_y, (self.CELL-6)//3 - 2, (self.CELL-6)//3 - 2))
                        pygame.draw.rect(self.screen, (30, 70, 30), (px, py, self.CELL, self.CELL), 2)
                    
                    # Draw barriers
                    for (x, y, hp, max_hp, barrier_type, active) in barrier_snap:
                        px, py = self.grid_x + x*self.CELL, self.grid_y + y*self.CELL
                        if barrier_type == "weak": base_color, border_color = WEAK_BARRIER_COLOR, (180, 150, 120)
                        elif barrier_type == "strong": base_color, border_color = STRONG_BARRIER_COLOR, (100, 70, 40)
                        elif barrier_type == "metal": base_color, border_color = METAL_BARRIER_COLOR, (100, 100, 110)
                        elif barrier_type == "orange": base_color, border_color = ORANGE_BARRIER_COLOR, (200, 100, 40)
                        elif barrier_type == "teal": base_color, border_color = TEAL_BARRIER_COLOR, (40, 160, 140)
                        else: base_color, border_color = WEAK_BARRIER_COLOR, (180, 150, 120)
                            
                        pygame.draw.rect(self.screen, base_color, (px, py, self.CELL, self.CELL))
                        pygame.draw.rect(self.screen, border_color, (px, py, self.CELL, self.CELL), 3)
                        
                        if barrier_type != "teal" and hp < max_hp:
                            health_ratio = hp / max_hp
                            health_width = int(self.CELL * health_ratio)
                            health_color = (255, 100, 100) if health_ratio < 0.3 else (255, 200, 100) if health_ratio < 0.6 else (100, 255, 100)
                            pygame.draw.rect(self.screen, health_color, (px, py + self.CELL - 6, health_width, 4))
                    
                    # Draw units
                    for (id, team, x, y, hp, alive, name, label, value, ai_behavior_str, individual_behavior_str) in unit_snap:
                        if not alive: continue
                        px, py = self.grid_x + x*self.CELL, self.grid_y + y*self.CELL
                        if team == 'A': 
                            color, shadow_color = TEAM_A_COLOR, (40, 120, 200)
                            name_text_color = (255, 255, 255)
                        elif team == 'B': 
                            color, shadow_color = TEAM_B_COLOR, (200, 60, 60)
                            name_text_color = (255, 255, 255)
                        else: 
                            color, shadow_color = TEAM_C_COLOR, (220, 190, 40)
                            # FIXED: Full black text for Team C in replay too
                            name_text_color = (0, 0, 0)
                        
                        pygame.draw.rect(self.screen, shadow_color, (px+4, py+4, self.CELL-6, self.CELL-6), border_radius=8)
                        pygame.draw.rect(self.screen, color, (px+3, py+3, self.CELL-6, self.CELL-6), border_radius=8)
                        
                        # Draw AI behavior indicator
                        ai_behavior = AIBehavior(ai_behavior_str)
                        effective_behavior = AIBehavior(individual_behavior_str) if individual_behavior_str else ai_behavior
                        
                        if effective_behavior != AIBehavior.DEFAULT:
                            behavior_color = {
                                AIBehavior.AGGRESSIVE: (255, 80, 80),
                                AIBehavior.DEFENSIVE: (80, 80, 255),
                                AIBehavior.SUPPORT: (80, 255, 80),
                                AIBehavior.CAPTURE: (255, 200, 80)
                            }.get(effective_behavior, (255, 255, 255))
                            
                            behavior_rect = pygame.Rect(px + self.CELL - 12, py + 2, 10, 10)
                            pygame.draw.rect(self.screen, behavior_color, behavior_rect, border_radius=2)
                            pygame.draw.rect(self.screen, (255, 255, 255), behavior_rect, 1, border_radius=2)
                        
                        if label:
                            label_bg = pygame.Rect(px + self.CELL//2 - 20, py - 15, 40, 14)
                            pygame.draw.rect(self.screen, (40, 40, 40), label_bg, border_radius=3)
                            pygame.draw.rect(self.screen, HILIGHT, label_bg, 1, border_radius=3)
                            label_text = self.font_small.render(label, True, HILIGHT)
                            self.screen.blit(label_text, label_text.get_rect(center=(px+self.CELL//2, py-8)))
                        
                        # FIXED: Same text positioning as in normal mode
                        name_text = self.font_small.render(name, True, name_text_color)
                        name_rect = name_text.get_rect(center=(px+self.CELL//2, py+self.CELL//2 - 10))
                        self.screen.blit(name_text, name_rect)
                        
                        hp_text = self.font_small.render(str(max(0, hp)), True, HP_TEXT)
                        hp_rect = hp_text.get_rect(center=(px+self.CELL//2, py+self.CELL//2 + 10))
                        self.screen.blit(hp_text, hp_rect)
                    
                    # Draw replay info
                    label_text = self.font_big.render(f"Replay: {state_label}", True, (255, 255, 200))
                    self.screen.blit(label_text, (self.grid_x + 10, 10))
                    
                    if len(self.replay_history) > 1:
                        progress = self.replay_index / (len(self.replay_history) - 1)
                        bar_width = self.grid_width - 20
                        bar_x = self.grid_x + 10
                        bar_y = 35
                        pygame.draw.rect(self.screen, (60, 60, 60), (bar_x, bar_y, bar_width, 8), border_radius=2)
                        pygame.draw.rect(self.screen, (100, 200, 255), (bar_x, bar_y, int(bar_width * progress), 8), border_radius=2)
                        progress_text = self.font_small.render(f"{self.replay_index}/{len(self.replay_history)-1}", True, (200, 200, 200))
                        self.screen.blit(progress_text, (bar_x + bar_width//2 - progress_text.get_width()//2, bar_y + 10))
            else:
                self.draw_units()
                self.draw_particles()

            self.draw_overlay()
            self.draw_sidebar()
            
            # Draw painting cursor if in terrain painting mode
            if self.terrain_painting and not self.replay_mode:
                mx, my = pygame.mouse.get_pos()
                if self.grid_x <= mx < self.grid_x + self.COLS*self.CELL and self.grid_y <= my < self.grid_y + self.ROWS*self.CELL:
                    gx = (mx - self.grid_x) // self.CELL
                    gy = (my - self.grid_y) // self.CELL
                    for dx in range(-self.paint_radius, self.paint_radius + 1):
                        for dy in range(-self.paint_radius, self.paint_radius + 1):
                            nx, ny = gx + dx, gy + dy
                            if 0 <= nx < self.COLS and 0 <= ny < self.ROWS:
                                px, py = self.grid_x + nx*self.CELL, self.grid_y + ny*self.CELL
                                cursor_surf = pygame.Surface((self.CELL, self.CELL), pygame.SRCALPHA)
                                color = TERRAIN_COLORS.get(self.current_terrain_type, (255, 255, 255, 100))
                                if color:
                                    cursor_surf.fill((color[0], color[1], color[2], 60))
                                    pygame.draw.rect(cursor_surf, (255, 255, 255, 120), (0, 0, self.CELL, self.CELL), 2)
                                    self.screen.blit(cursor_surf, (px, py))
            
            # Draw control point placing cursor
            if self.control_point_placing and not self.replay_mode:
                mx, my = pygame.mouse.get_pos()
                if self.grid_x <= mx < self.grid_x + self.COLS*self.CELL and self.grid_y <= my < self.grid_y + self.ROWS*self.CELL:
                    gx = (mx - self.grid_x) // self.CELL
                    gy = (my - self.grid_y) // self.CELL
                    px, py = self.grid_x + gx*self.CELL, self.grid_y + gy*self.CELL
                    
                    # Draw control point radius preview
                    radius_px = 5 * self.CELL
                    preview_surf = pygame.Surface((radius_px * 2, radius_px * 2), pygame.SRCALPHA)
                    pygame.draw.circle(preview_surf, (*CONTROL_POINT_NEUTRAL[:3], 80), (radius_px, radius_px), radius_px)
                    pygame.draw.circle(preview_surf, (255, 255, 255, 120), (radius_px, radius_px), radius_px, 2)
                    self.screen.blit(preview_surf, (px - radius_px + self.CELL//2, py - radius_px + self.CELL//2))
                    
                    # Draw center symbol preview
                    center_rect = pygame.Rect(px + self.CELL//2 - 10, py + self.CELL//2 - 10, 20, 20)
                    pygame.draw.rect(self.screen, (255, 255, 255, 150), center_rect, border_radius=4, width=2)
                    pygame.draw.line(self.screen, (255, 255, 255, 150), 
                                   (px + self.CELL//2 - 5, py + self.CELL//2),
                                   (px + self.CELL//2 + 5, py + self.CELL//2), 3)
                    pygame.draw.line(self.screen, (255, 255, 255, 150),
                                   (px + self.CELL//2, py + self.CELL//2 - 5),
                                   (px + self.CELL//2, py + self.CELL//2 + 5), 3)
            
            pygame.display.flip()

if __name__ == "__main__":
    BattleSim().run()
