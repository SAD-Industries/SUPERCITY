
# Imports
import pygame
import sys
import threading
import time
from population_ai import analyze_city

pygame.init()

# Window Configuration
WINDOWED_SIZE = (1000, 700)
fullscreen = False

screen = pygame.display.set_mode(WINDOWED_SIZE)
pygame.display.set_caption("SUPERCITY")

WIDTH, HEIGHT = screen.get_size()

# FPS Stabilization
clock = pygame.time.Clock()
FPS = 60

# Colors
BACKGROUND = (22, 30, 42)
PANEL = (32, 45, 60)
WHITE = (245, 248, 250)
GREEN = (70, 200, 125)
MUTED = (155, 170, 185)
RED = (230, 80, 80)

# Fonts
title_font = pygame.font.Font(None, 76)
subtitle_font = pygame.font.Font(None, 30)
small_font = pygame.font.Font(None, 22)

# Game State
game_state = "menu"
game_mode = None

# City Settings
MAP_SIZES = {
    "Small": (6, 5, 75),
    "Medium": (10, 7, 58),
    "Big": (16, 11, 35)
}

map_size = "Medium"

TILE_SIZE = 58
GRID_COLS = 10
GRID_ROWS = 7

# City Data
money = 1200
population = 0
pollution = 0

buildings = {
    "House": {
        "cost": 150,
        "population": 20,
        "pollution": 0,
        "jobs": 0,
        "energy": -5,
        "color": (210, 180, 140)
    },
    "Park": {
        "cost": 100,
        "population": 0,
        "pollution": -5,
        "jobs": 0,
        "energy": 0,
        "color": (50, 190, 90)
    },
    "Factory": {
        "cost": 300,
        "population": 0,
        "pollution": 25,
        "jobs": 30,
        "energy": -20,
        "color": (120, 125, 135)
    },
    "Solar Farm": {
        "cost": 250,
        "population": 0,
        "pollution": -10,
        "jobs": 8,
        "energy": 40,
        "color": (70, 160, 220)
    },
    "Road": {
        "cost": 25,
        "population": 0,
        "pollution": 0,
        "jobs": 0,
        "energy": 0,
        "color": (65, 70, 80)
    },
    "Supermarket": {
        "cost": 250,
        "population": 0,
        "pollution": 3,
        "jobs": 10,
        "energy": -10,
        "color": (230, 190, 70)
    }
}

selected_building = "House"

city_grid = [
    [None for col in range(GRID_COLS)]
    for row in range(GRID_ROWS)
]

# Economy Settings
TAX_INTERVAL = 10000
TAX_PER_CUSTOMER = 1
CUSTOMERS_PER_SUPERMARKET = 50

last_tax_time = pygame.time.get_ticks()
tax_collected = 0

print("Welcome to SUPERCITY!")
print("Enjoy!")

# AI Population Engine
AI_UPDATE_INTERVAL = 60

ai_result = None
ai_error = None
ai_busy = False
ai_last_request = 0

ai_lock = threading.Lock()


# Responsive Layout
def get_game_layout():

    width, height = screen.get_size()

    panel_width = min(250, max(210, width // 4))
    left_width = width - panel_width - 60

    base_tile_size = MAP_SIZES[map_size][2]

    available_tile_height = max(
        20,
        (height - 330) // GRID_ROWS
    )

    available_tile_width = max(
        20,
        (left_width - 40) // GRID_COLS
    )

    tile_size = min(
        base_tile_size,
        available_tile_height,
        available_tile_width
    )

    grid_width = GRID_COLS * tile_size

    grid_x = 30 + (left_width - grid_width) // 2
    grid_y = 215

    panel_x = width - panel_width - 25

    panel_height = max(
        250,
        min(420, height - 290)
    )

    ai_panel = pygame.Rect(
        panel_x,
        210,
        panel_width,
        panel_height
    )

    return grid_x, grid_y, tile_size, ai_panel


# Energy Calculations
def get_energy_statistics():

    energy_generated = 0
    energy_consumed = 0

    for row in city_grid:

        for name in row:

            if name is not None:

                energy = buildings[name]["energy"]

                if energy > 0:
                    energy_generated += energy

                elif energy < 0:
                    energy_consumed += abs(energy)

    energy_surplus = energy_generated - energy_consumed

    if energy_consumed > 0:

        renewable_percentage = (
            min(energy_generated, energy_consumed)
            / energy_consumed
        ) * 100

    else:
        renewable_percentage = 0

    return {
        "generated": energy_generated,
        "consumed": energy_consumed,
        "surplus": energy_surplus,
        "renewable_percentage": renewable_percentage
    }


# City Statistics
def get_city_statistics():

    building_counts = {
        name: 0 for name in buildings
    }

    available_jobs = 0

    for row in city_grid:

        for name in row:

            if name is not None:

                building_counts[name] += 1
                available_jobs += buildings[name]["jobs"]

    employed = min(population, available_jobs)
    unemployed = max(0, population - employed)

    if population > 0:
        employment_rate = employed / population * 100
    else:
        employment_rate = 0

    energy_stats = get_energy_statistics()

    return {
        "map_size": map_size,
        "game_mode": game_mode,
        "budget": "Unlimited" if game_mode == "free" else money,
        "population": population,
        "pollution": pollution,
        "employment": {
            "available_jobs": available_jobs,
            "employed": employed,
            "unemployed": unemployed,
            "employment_rate": round(employment_rate, 1)
        },
        "energy": energy_stats,
        "buildings": building_counts,
        "last_tax_collected": tax_collected
    }


# Text Wrapping
def draw_wrapped_text(
    surface,
    message,
    font,
    color,
    x,
    y,
    max_width,
    max_height
):

    words = str(message).split()
    lines = []
    current_line = ""

    for word in words:

        test_line = (
            current_line + " " + word
            if current_line else word
        )

        if font.size(test_line)[0] <= max_width:

            current_line = test_line

        else:

            if current_line:
                lines.append(current_line)

            current_line = word

    if current_line:
        lines.append(current_line)

    line_height = font.get_linesize() + 2
    max_lines = max(1, max_height // line_height)

    for line in lines[:max_lines]:

        rendered = font.render(line, True, color)
        surface.blit(rendered, (x, y))

        y += line_height

    return y


# Population AI
def run_population_ai(city_stats):

    global ai_result, ai_error, ai_busy

    try:

        result = analyze_city(city_stats)

        with ai_lock:
            ai_result = result
            ai_error = None

    except Exception as error:

        print(
            "POPULATION AI ERROR:",
            repr(error),
            flush=True
        )

        with ai_lock:
            ai_error = str(error)

    finally:

        with ai_lock:
            ai_busy = False


def request_population_ai(city_stats):

    global ai_busy, ai_error

    with ai_lock:

        if ai_busy:
            return False

        ai_busy = True
        ai_error = None

    thread = threading.Thread(
        target=run_population_ai,
        args=(city_stats,),
        daemon=True
    )

    thread.start()

    return True


# Fullscreen Toggle
def toggle_fullscreen():

    global screen, fullscreen

    fullscreen = not fullscreen

    if fullscreen:

        screen = pygame.display.set_mode(
            (0, 0),
            pygame.FULLSCREEN
        )

    else:

        screen = pygame.display.set_mode(
            WINDOWED_SIZE
        )

    pygame.display.set_caption("SUPERCITY")


# Main Loop
running = True

while running:

    WIDTH, HEIGHT = screen.get_size()

    for event in pygame.event.get():

        if event.type == pygame.QUIT:

            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_f:

                toggle_fullscreen()

            elif event.key == pygame.K_ESCAPE and fullscreen:

                toggle_fullscreen()

            elif game_state == "game":

                if event.key == pygame.K_r:

                    if request_population_ai(
                        get_city_statistics()
                    ):

                        ai_last_request = time.monotonic()

                        print(
                            "Population AI refresh requested!"
                        )

                    else:

                        print(
                            "Population AI is already analyzing."
                        )

                elif event.key == pygame.K_1:
                    selected_building = "House"

                elif event.key == pygame.K_2:
                    selected_building = "Park"

                elif event.key == pygame.K_3:
                    selected_building = "Factory"

                elif event.key == pygame.K_4:
                    selected_building = "Solar Farm"

                elif event.key == pygame.K_5:
                    selected_building = "Road"

                elif event.key == pygame.K_6:
                    selected_building = "Supermarket"

                elif event.key == pygame.K_0:
                    selected_building = "Delete"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            if game_state == "menu":

                normal_button = pygame.Rect(
                    WIDTH // 2 - 150,
                    HEIGHT // 2 + 55,
                    300,
                    60
                )

                free_button = pygame.Rect(
                    WIDTH // 2 - 150,
                    HEIGHT // 2 + 130,
                    300,
                    60
                )

                if normal_button.collidepoint(event.pos):

                    game_mode = "normal"
                    game_state = "size"

                elif free_button.collidepoint(event.pos):

                    game_mode = "free"
                    game_state = "size"

            elif game_state == "size":

                size_buttons = {
                    "Small": pygame.Rect(
                        WIDTH // 2 - 330,
                        HEIGHT // 2 + 80,
                        200,
                        75
                    ),
                    "Medium": pygame.Rect(
                        WIDTH // 2 - 100,
                        HEIGHT // 2 + 80,
                        200,
                        75
                    ),
                    "Big": pygame.Rect(
                        WIDTH // 2 + 130,
                        HEIGHT // 2 + 80,
                        200,
                        75
                    )
                }

                for size, button in size_buttons.items():

                    if button.collidepoint(event.pos):

                        map_size = size

                        GRID_COLS, GRID_ROWS, TILE_SIZE = (
                            MAP_SIZES[size]
                        )

                        city_grid = [
                            [None for col in range(GRID_COLS)]
                            for row in range(GRID_ROWS)
                        ]

                        money = 1200
                        population = 0
                        pollution = 0
                        tax_collected = 0

                        last_tax_time = pygame.time.get_ticks()

                        selected_building = "House"

                        with ai_lock:

                            ai_result = None
                            ai_error = None

                        ai_last_request = 0

                        game_state = "game"

                        break

            elif game_state == "game":

                grid_x, grid_y, tile_size, ai_panel = (
                    get_game_layout()
                )

                mouse_x, mouse_y = event.pos

                col = (mouse_x - grid_x) // tile_size
                row = (mouse_y - grid_y) // tile_size

                grid_rect = pygame.Rect(
                    grid_x,
                    grid_y,
                    GRID_COLS * tile_size,
                    GRID_ROWS * tile_size
                )

                if grid_rect.collidepoint(event.pos):

                    existing_building = city_grid[row][col]

                    if selected_building == "Delete":

                        if existing_building is not None:

                            building = buildings[existing_building]

                            if game_mode == "normal":

                                money += building["cost"] // 2

                            population -= building["population"]
                            pollution -= building["pollution"]

                            city_grid[row][col] = None

                    elif existing_building is None:

                        building = buildings[selected_building]
                        cost = building["cost"]

                        if game_mode == "free" or money >= cost:

                            city_grid[row][col] = selected_building

                            if game_mode == "normal":

                                money -= cost

                            population += building["population"]
                            pollution += building["pollution"]

    # Employment Calculation
    available_jobs = sum(
        buildings[name]["jobs"]
        for row in city_grid
        for name in row
        if name is not None
    )

    employed = min(population, available_jobs)

    unemployed = max(0, population - employed)

    if population > 0:

        employment_rate = (
            employed / population
        ) * 100

    else:

        employment_rate = 0

    # Tax Collection
    current_time = pygame.time.get_ticks()

    if (
        game_state == "game"
        and current_time - last_tax_time >= TAX_INTERVAL
    ):

        supermarket_count = sum(
            row.count("Supermarket")
            for row in city_grid
        )

        customers = min(
            population,
            supermarket_count * CUSTOMERS_PER_SUPERMARKET
        )

        tax_collected = customers * TAX_PER_CUSTOMER

        if game_mode == "normal":

            money += tax_collected

        last_tax_time = current_time

    # Automatic AI Population Updates
    if game_state == "game":

        current_ai_time = time.monotonic()

        if (
            current_ai_time - ai_last_request
            >= AI_UPDATE_INTERVAL
        ):

            city_stats = get_city_statistics()

            if request_population_ai(city_stats):

                ai_last_request = current_ai_time

    # Screen Background
    screen.fill(BACKGROUND)

    # Main Menu
    if game_state == "menu":

        title = title_font.render(
            "SUPERCITY",
            True,
            WHITE
        )

        subtitle = subtitle_font.render(
            "BUILD SMART. LIVE GREEN.",
            True,
            GREEN
        )

        tagline = small_font.render(
            "Create a city. Protect its future.",
            True,
            MUTED
        )

        screen.blit(
            title,
            (
                WIDTH // 2 - title.get_width() // 2,
                HEIGHT // 2 - 160
            )
        )

        screen.blit(
            subtitle,
            (
                WIDTH // 2 - subtitle.get_width() // 2,
                HEIGHT // 2 - 75
            )
        )

        screen.blit(
            tagline,
            (
                WIDTH // 2 - tagline.get_width() // 2,
                HEIGHT // 2 - 25
            )
        )

        pygame.draw.rect(
            screen,
            GREEN,
            (
                WIDTH // 2 - 150,
                HEIGHT // 2 + 35,
                300,
                4
            ),
            border_radius=2
        )

        normal_button = pygame.Rect(
            WIDTH // 2 - 150,
            HEIGHT // 2 + 55,
            300,
            60
        )

        free_button = pygame.Rect(
            WIDTH // 2 - 150,
            HEIGHT // 2 + 130,
            300,
            60
        )

        pygame.draw.rect(
            screen,
            GREEN,
            normal_button,
            border_radius=12
        )

        normal_text = subtitle_font.render(
            "NORMAL MODE",
            True,
            BACKGROUND
        )

        screen.blit(
            normal_text,
            (
                normal_button.centerx - normal_text.get_width() // 2,
                normal_button.centery - normal_text.get_height() // 2
            )
        )

        pygame.draw.rect(
            screen,
            PANEL,
            free_button,
            border_radius=12
        )

        free_text = subtitle_font.render(
            "FREE RUN",
            True,
            WHITE
        )

        screen.blit(
            free_text,
            (
                free_button.centerx - free_text.get_width() // 2,
                free_button.centery - free_text.get_height() // 2
            )
        )

        fullscreen_text = small_font.render(
            "Press F to toggle fullscreen",
            True,
            MUTED
        )

        screen.blit(
            fullscreen_text,
            (
                WIDTH // 2 - fullscreen_text.get_width() // 2,
                HEIGHT - 45
            )
        )

    # Map Size Menu
    elif game_state == "size":

        title = title_font.render(
            "CHOOSE MAP SIZE",
            True,
            WHITE
        )

        screen.blit(
            title,
            (
                WIDTH // 2 - title.get_width() // 2,
                HEIGHT // 2 - 130
            )
        )

        subtitle = subtitle_font.render(
            "How big will your city be?",
            True,
            GREEN
        )

        screen.blit(
            subtitle,
            (
                WIDTH // 2 - subtitle.get_width() // 2,
                HEIGHT // 2 - 35
            )
        )

        size_buttons = {
            "Small": pygame.Rect(
                WIDTH // 2 - 330,
                HEIGHT // 2 + 80,
                200,
                75
            ),
            "Medium": pygame.Rect(
                WIDTH // 2 - 100,
                HEIGHT // 2 + 80,
                200,
                75
            ),
            "Big": pygame.Rect(
                WIDTH // 2 + 130,
                HEIGHT // 2 + 80,
                200,
                75
            )
        }

        for size, button in size_buttons.items():

            pygame.draw.rect(
                screen,
                PANEL,
                button,
                border_radius=12
            )

            size_text = subtitle_font.render(
                size.upper(),
                True,
                WHITE
            )

            screen.blit(
                size_text,
                (
                    button.centerx - size_text.get_width() // 2,
                    button.centery - size_text.get_height() // 2
                )
            )

        fullscreen_text = small_font.render(
            "Press F to toggle fullscreen",
            True,
            MUTED
        )

        screen.blit(
            fullscreen_text,
            (
                WIDTH // 2 - fullscreen_text.get_width() // 2,
                HEIGHT - 45
            )
        )

    # Main Game
    elif game_state == "game":

        grid_x, grid_y, tile_size, ai_panel = (
            get_game_layout()
        )

        energy_stats = get_energy_statistics()

        # City Title
        city_title = title_font.render(
            "YOUR CITY",
            True,
            WHITE
        )

        screen.blit(city_title, (30, 20))

        # Main Statistics
        if game_mode == "normal":

            money_text = subtitle_font.render(
                f"Budget: ${money:,}",
                True,
                GREEN
            )

        else:

            money_text = subtitle_font.render(
                "Budget: UNLIMITED",
                True,
                GREEN
            )

        screen.blit(money_text, (30, 100))

        population_text = subtitle_font.render(
            f"Population: {population}",
            True,
            WHITE
        )

        screen.blit(population_text, (350, 100))

        pollution_text = subtitle_font.render(
            f"Pollution: {pollution}",
            True,
            WHITE
        )

        screen.blit(pollution_text, (680, 100))

        # Employment Statistics
        jobs_text = small_font.render(
            f"Available Jobs: {available_jobs}",
            True,
            GREEN
        )

        screen.blit(jobs_text, (30, 140))

        employed_text = small_font.render(
            f"Employed: {employed}",
            True,
            WHITE
        )

        screen.blit(employed_text, (260, 140))

        unemployed_text = small_font.render(
            f"Unemployed: {unemployed}",
            True,
            WHITE
        )

        screen.blit(unemployed_text, (450, 140))

        rate_text = small_font.render(
            f"Employment: {employment_rate:.1f}%",
            True,
            GREEN
        )

        screen.blit(rate_text, (680, 140))

        # Energy Dashboard
        generated_text = small_font.render(
            f"Generated: {energy_stats['generated']} units",
            True,
            GREEN
        )

        screen.blit(generated_text, (30, 175))

        consumed_text = small_font.render(
            f"Consumed: {energy_stats['consumed']} units",
            True,
            WHITE
        )

        screen.blit(consumed_text, (260, 175))

        surplus = energy_stats["surplus"]

        if surplus > 0:
            balance_label = "Surplus"
            balance_color = GREEN

        elif surplus < 0:
            balance_label = "Shortage"
            balance_color = RED

        else:
            balance_label = "Balanced"
            balance_color = WHITE

        balance_text = small_font.render(
            f"{balance_label}: {abs(surplus)} units",
            True,
            balance_color
        )

        screen.blit(balance_text, (510, 175))

        renewable_text = small_font.render(
            f"Renewable: {energy_stats['renewable_percentage']:.1f}%",
            True,
            GREEN
        )

        screen.blit(renewable_text, (750, 175))

        # AI Population Report
        pygame.draw.rect(
            screen,
            PANEL,
            ai_panel,
            border_radius=10
        )

        panel_x = ai_panel.x + 12
        panel_width = ai_panel.width - 24

        ai_title = subtitle_font.render(
            "POPULATION AI",
            True,
            GREEN
        )

        screen.blit(
            ai_title,
            (panel_x, ai_panel.y + 15)
        )

        with ai_lock:

            current_ai_result = ai_result
            current_ai_error = ai_error
            current_ai_busy = ai_busy

        if current_ai_result is not None:

            mood_text = small_font.render(
                f"Mood: {current_ai_result['mood']}",
                True,
                GREEN
            )

            screen.blit(
                mood_text,
                (panel_x, ai_panel.y + 55)
            )

            score_text = small_font.render(
                f"Satisfaction: {current_ai_result['satisfaction']}%",
                True,
                WHITE
            )

            screen.blit(
                score_text,
                (panel_x, ai_panel.y + 80)
            )

            feedback_title = small_font.render(
                "Population feedback:",
                True,
                GREEN
            )

            screen.blit(
                feedback_title,
                (panel_x, ai_panel.y + 115)
            )

            next_y = draw_wrapped_text(
                screen,
                current_ai_result["explanation"],
                small_font,
                WHITE,
                panel_x,
                ai_panel.y + 140,
                panel_width,
                100
            )

            suggestion_title_y = next_y + 10

            suggestion_title = small_font.render(
                "AI Suggestion:",
                True,
                GREEN
            )

            screen.blit(
                suggestion_title,
                (panel_x, suggestion_title_y)
            )

            suggestion_y = suggestion_title_y + 25

            refresh_y = ai_panel.bottom - 30

            suggestion_height = max(
                1,
                refresh_y - suggestion_y - 10
            )

            draw_wrapped_text(
                screen,
                current_ai_result["suggestion"],
                small_font,
                WHITE,
                panel_x,
                suggestion_y,
                panel_width,
                suggestion_height
            )

        elif current_ai_busy:

            draw_wrapped_text(
                screen,
                "Analyzing population...",
                small_font,
                WHITE,
                panel_x,
                ai_panel.y + 65,
                panel_width,
                100
            )

        elif current_ai_error:

            draw_wrapped_text(
                screen,
                "AI connection failed. Press R to retry.",
                small_font,
                RED,
                panel_x,
                ai_panel.y + 65,
                panel_width,
                120
            )

        else:

            draw_wrapped_text(
                screen,
                "Waiting for analysis...",
                small_font,
                MUTED,
                panel_x,
                ai_panel.y + 65,
                panel_width,
                100
            )

        refresh_text = small_font.render(
            "Press R to refresh",
            True,
            MUTED
        )

        screen.blit(
            refresh_text,
            (
                panel_x,
                ai_panel.bottom - 25
            )
        )

        # City Grid
        for row in range(GRID_ROWS):

            for col in range(GRID_COLS):

                tile_x = grid_x + col * tile_size
                tile_y = grid_y + row * tile_size

                tile = pygame.Rect(
                    tile_x,
                    tile_y,
                    tile_size - 3,
                    tile_size - 3
                )

                pygame.draw.rect(
                    screen,
                    (65, 105, 85),
                    tile,
                    border_radius=4
                )

                building_name = city_grid[row][col]

                if building_name is not None:

                    building_color = buildings[building_name]["color"]

                    pygame.draw.rect(
                        screen,
                        building_color,
                        tile.inflate(-10, -10),
                        border_radius=5
                    )

        # Building Controls
        controls_y = HEIGHT - 85

        controls_1 = small_font.render(
            "1 House | 2 Park | 3 Factory | 4 Solar Farm",
            True,
            WHITE
        )

        controls_2 = small_font.render(
            "5 Road | 6 Supermarket | 0 Delete",
            True,
            WHITE
        )

        controls_3 = small_font.render(
            f"Selected: {selected_building}   |   F Fullscreen",
            True,
            GREEN
        )

        screen.blit(
            controls_1,
            (30, controls_y)
        )

        screen.blit(
            controls_2,
            (30, controls_y + 25)
        )

        screen.blit(
            controls_3,
            (30, controls_y + 50)
        )

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()