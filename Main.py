
# Imports
import pygame
import sys
import threading
import time
from population_ai import analyze_city

pygame.init()

# Window Configuration
WIDTH = 1000
HEIGHT = 700

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("SUPERCITY")

# FPS Stabilization
clock = pygame.time.Clock()
FPS = 60

# Colors
BACKGROUND = (22, 30, 42)
PANEL = (32, 45, 60)
WHITE = (245, 248, 250)
GREEN = (70, 200, 125)
MUTED = (155, 170, 185)

# Fonts
title_font = pygame.font.Font(None, 88)
subtitle_font = pygame.font.Font(None, 32)
small_font = pygame.font.Font(None, 24)

# Game State
game_state = "menu"
game_mode = None

# Buttons
normal_button = pygame.Rect(350, 475, 300, 60)
free_button = pygame.Rect(350, 550, 300, 60)

size_buttons = {
    "Small": pygame.Rect(140, 470, 200, 75),
    "Medium": pygame.Rect(400, 470, 200, 75),
    "Big": pygame.Rect(660, 470, 200, 75)
}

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

GRID_X = 210
GRID_Y = 170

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
        "color": (210, 180, 140)
    },
    "Park": {
        "cost": 100,
        "population": 0,
        "pollution": -5,
        "jobs": 0,
        "color": (50, 190, 90)
    },
    "Factory": {
        "cost": 300,
        "population": 0,
        "pollution": 25,
        "jobs": 30,
        "color": (120, 125, 135)
    },
    "Solar Farm": {
        "cost": 250,
        "population": 0,
        "pollution": -10,
        "jobs": 8,
        "color": (70, 160, 220)
    },
    "Road": {
        "cost": 25,
        "population": 0,
        "pollution": 0,
        "jobs": 0,
        "color": (65, 70, 80)
    },
    "Supermarket": {
        "cost": 250,
        "population": 0,
        "pollution": 3,
        "jobs": 10,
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
        "buildings": building_counts,
        "last_tax_collected": tax_collected
    }


def draw_wrapped_text(surface, message, font, color,
                      x, y, max_width, max_height):

    words = str(message).split()
    lines = []
    current_line = ""

    for word in words:

        test_line = current_line + " " + word if current_line else word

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


def run_population_ai(city_stats):

    global ai_result, ai_error, ai_busy

    try:

        result = analyze_city(city_stats)

        with ai_lock:
            ai_result = result
            ai_error = None

    except Exception as error:

        print("POPULATION AI ERROR:", repr(error), flush=True)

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


# Main Loop
running = True

while running:

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN and game_state == "game":

            if event.key == pygame.K_r:

                if request_population_ai(get_city_statistics()):

                    ai_last_request = time.monotonic()
                    print("Population AI refresh requested!")

                else:
                    print("Population AI is already analyzing.")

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

                if normal_button.collidepoint(event.pos):
                    game_mode = "normal"
                    game_state = "size"

                elif free_button.collidepoint(event.pos):
                    game_mode = "free"
                    game_state = "size"

            elif game_state == "size":

                for size, button in size_buttons.items():

                    if button.collidepoint(event.pos):

                        map_size = size

                        GRID_COLS, GRID_ROWS, TILE_SIZE = MAP_SIZES[size]

                        GRID_X = (WIDTH - GRID_COLS * TILE_SIZE) // 2
                        GRID_Y = 170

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

                mouse_x, mouse_y = event.pos

                col = (mouse_x - GRID_X) // TILE_SIZE
                row = (mouse_y - GRID_Y) // TILE_SIZE

                if 0 <= col < GRID_COLS and 0 <= row < GRID_ROWS:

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
        employment_rate = (employed / population) * 100
    else:
        employment_rate = 0

    # Tax Collection
    current_time = pygame.time.get_ticks()

    if game_state == "game" and current_time - last_tax_time >= TAX_INTERVAL:

        supermarket_count = sum(
            row.count("Supermarket") for row in city_grid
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

        if current_ai_time - ai_last_request >= AI_UPDATE_INTERVAL:

            city_stats = get_city_statistics()

            if request_population_ai(city_stats):
                ai_last_request = current_ai_time

    screen.fill(BACKGROUND)

    if game_state == "menu":

        title = title_font.render("SUPERCITY", True, WHITE)
        subtitle = subtitle_font.render(
            "BUILD SMART. LIVE GREEN.", True, GREEN
        )
        tagline = small_font.render(
            "Create a city. Protect its future.", True, MUTED
        )

        screen.blit(title, (
            WIDTH // 2 - title.get_width() // 2, 230
        ))

        screen.blit(subtitle, (
            WIDTH // 2 - subtitle.get_width() // 2, 315
        ))

        screen.blit(tagline, (
            WIDTH // 2 - tagline.get_width() // 2, 380
        ))

        pygame.draw.rect(
            screen, GREEN, (350, 425, 300, 4), border_radius=2
        )

        pygame.draw.rect(
            screen, GREEN, normal_button, border_radius=12
        )

        normal_text = subtitle_font.render(
            "NORMAL MODE", True, BACKGROUND
        )

        screen.blit(normal_text, (
            normal_button.centerx - normal_text.get_width() // 2,
            normal_button.centery - normal_text.get_height() // 2
        ))

        pygame.draw.rect(
            screen, PANEL, free_button, border_radius=12
        )

        free_text = subtitle_font.render(
            "FREE RUN", True, WHITE
        )

        screen.blit(free_text, (
            free_button.centerx - free_text.get_width() // 2,
            free_button.centery - free_text.get_height() // 2
        ))

    elif game_state == "size":

        title = title_font.render("CHOOSE MAP SIZE", True, WHITE)
        screen.blit(title, (
            WIDTH // 2 - title.get_width() // 2, 230
        ))

        subtitle = subtitle_font.render(
            "How big will your city be?", True, GREEN
        )
        screen.blit(subtitle, (
            WIDTH // 2 - subtitle.get_width() // 2, 340
        ))

        for size, button in size_buttons.items():

            pygame.draw.rect(
                screen, PANEL, button, border_radius=12
            )

            size_text = subtitle_font.render(
                size.upper(), True, WHITE
            )

            screen.blit(size_text, (
                button.centerx - size_text.get_width() // 2,
                button.centery - size_text.get_height() // 2
            ))

    elif game_state == "game":

        city_title = title_font.render("YOUR CITY", True, WHITE)
        screen.blit(city_title, (40, 25))

        if game_mode == "normal":

            money_text = subtitle_font.render(
                f"Budget: ${money:,}", True, GREEN
            )

        else:

            money_text = subtitle_font.render(
                "Budget: UNLIMITED", True, GREEN
            )

        screen.blit(money_text, (40, 105))

        population_text = subtitle_font.render(
            f"Population: {population}", True, WHITE
        )
        screen.blit(population_text, (400, 105))

        pollution_text = subtitle_font.render(
            f"Pollution: {pollution}", True, WHITE
        )
        screen.blit(pollution_text, (700, 105))

        jobs_text = small_font.render(
            f"Available Jobs: {available_jobs}", True, GREEN
        )
        screen.blit(jobs_text, (40, 140))

        employed_text = small_font.render(
            f"Employed: {employed}", True, WHITE
        )
        screen.blit(employed_text, (300, 140))

        unemployed_text = small_font.render(
            f"Unemployed: {unemployed}", True, WHITE
        )
        screen.blit(unemployed_text, (500, 140))

        rate_text = small_font.render(
            f"Employment Rate: {employment_rate:.1f}%", True, GREEN
        )
        screen.blit(rate_text, (730, 140))

        menu_text = small_font.render(
            "1 House ($150) | 2 Park ($100) | 3 Factory ($300) | 4 Solar Farm ($250) | 5 Road ($25)",
            True, WHITE
        )
        screen.blit(menu_text, (210, 610))

        menu_text2 = small_font.render(
            "6 Supermarket ($250) | 0 Delete | R Refresh AI",
            True, WHITE
        )
        screen.blit(menu_text2, (210, 630))

        selected_text = small_font.render(
            f"Selected: {selected_building}", True, GREEN
        )
        screen.blit(selected_text, (210, 655))

        # AI Population Report
        ai_panel = pygame.Rect(790, 170, 200, 420)

        pygame.draw.rect(
            screen, PANEL, ai_panel, border_radius=10
        )

        ai_title = subtitle_font.render(
            "POPULATION AI", True, GREEN
        )
        screen.blit(ai_title, (800, 185))

        with ai_lock:
            current_ai_result = ai_result
            current_ai_error = ai_error
            current_ai_busy = ai_busy

        if current_ai_result is not None:

            mood_text = small_font.render(
                f"Mood: {current_ai_result['mood']}",
                True, GREEN
            )
            screen.blit(mood_text, (800, 225))

            score_text = small_font.render(
                f"Satisfaction: {current_ai_result['satisfaction']}%",
                True, WHITE
            )
            screen.blit(score_text, (800, 250))

            feedback_title = small_font.render(
                "Population feedback:", True, GREEN
            )
            screen.blit(feedback_title, (800, 285))

            next_y = draw_wrapped_text(
                screen,
                current_ai_result["explanation"],
                small_font,
                WHITE,
                800,
                310,
                180,
                105
            )

            suggestion_title_y = next_y + 10

            suggestion_title = small_font.render(
                "AI Suggestion:", True, GREEN
            )
            screen.blit(
                suggestion_title,
                (800, suggestion_title_y)
            )

            suggestion_y = suggestion_title_y + 25
            suggestion_height = max(1, 575 - suggestion_y)

            draw_wrapped_text(
                screen,
                current_ai_result["suggestion"],
                small_font,
                WHITE,
                800,
                suggestion_y,
                180,
                suggestion_height
            )

        elif current_ai_busy:

            draw_wrapped_text(
                screen,
                "Analyzing population...",
                small_font,
                WHITE,
                800,
                225,
                180,
                100
            )

        elif current_ai_error:

            draw_wrapped_text(
                screen,
                "AI connection failed. Press R to retry.",
                small_font,
                (230, 80, 80),
                800,
                225,
                180,
                100
            )

        else:

            draw_wrapped_text(
                screen,
                "Waiting for analysis...",
                small_font,
                MUTED,
                800,
                225,
                180,
                100
            )

        screen.blit(
            small_font.render(
                "Press R to refresh", True, MUTED
            ),
            (800, 550)
        )

        # City Grid
        for row in range(GRID_ROWS):

            for col in range(GRID_COLS):

                tile_x = GRID_X + col * TILE_SIZE
                tile_y = GRID_Y + row * TILE_SIZE

                tile = pygame.Rect(
                    tile_x,
                    tile_y,
                    TILE_SIZE - 3,
                    TILE_SIZE - 3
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

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
sys.exit()